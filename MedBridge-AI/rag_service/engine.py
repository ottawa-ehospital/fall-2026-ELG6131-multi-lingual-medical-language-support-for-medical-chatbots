"""MedBridge-AI: local adaptation of professor's PDF -> embeddings -> RAG workflow.

Stage 4 adds a conservative relevance filter using cosine similarity between
stored document embeddings and the question embedding. Retrieval similarity is
NOT a clinical accuracy score and cannot alone establish that a passage answers
a medical question. The chatbot applies an additional evidence coverage check.

Keep the existing rag_service/storage database: no re-indexing is required.
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
from typing import Any

from .source_policy import is_retired, active_source_where

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCUMENT_DIR = PROJECT_ROOT / "rag_service" / "documents"
STORAGE_DIR = PROJECT_ROOT / "rag_service" / "storage"
COLLECTION_NAME = "medbridge_professor_adapted_medical"
EMBEDDING_MODEL = "text-embedding-3-small"
# A starting point only. Tune against measured English/Arabic/French/Spanish
# in-domain and out-of-domain test sets; do not call it a validated cutoff.
DEFAULT_MIN_COSINE_SIMILARITY = 0.42


def get_collection():
    import chromadb
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    database = chromadb.PersistentClient(path=str(STORAGE_DIR))
    return database.get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=None
    )


def passage_count() -> int:
    return get_collection().count()


def extract_pdf_passages(pdf_path: Path) -> list[dict[str, Any]]:
    import pymupdf
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(chunk_size=950, chunk_overlap=130)
    passages: list[dict[str, Any]] = []
    with pymupdf.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf):
            page_text = page.get_text("text") or ""
            for chunk_index, chunk in enumerate(splitter.split_text(page_text)):
                if not chunk.strip():
                    continue
                signature = f"{pdf_path.name}:{page_index+1}:{chunk_index}:{chunk}"
                passages.append({
                    "id": hashlib.sha256(signature.encode("utf-8")).hexdigest(),
                    "text": chunk,
                    "metadata": {
                        "source": pdf_path.name,
                        "page": page_index + 1,
                        "chunk": chunk_index,
                    },
                })
    return passages


def index_approved_pdfs(*, prune_missing_sources: bool = False) -> tuple[int, int]:
    """Sync approved PDFs with Chroma, embedding only new/changed passages.

    Returns (number_of_PDFs_processed, number_of_passages_embedded).
    PDF filenames serve as document identifiers. PDFs removed from the documents
    folder are preserved by default so a misplaced PDF cannot silently delete
    previously indexed material. Explicit pruning is opt-in.

    This preserves embeddings for unchanged passage IDs, reducing repeated API
    calls. It does not validate source medical quality or freshness.
    """
    pdf_files = sorted(DOCUMENT_DIR.glob("*.pdf"))
    if not pdf_files:
        raise ValueError("No PDFs found in rag_service/documents. No data was deleted.")

    collection = get_collection()
    existing = collection.get(include=["metadatas"])
    existing_ids = existing.get("ids") or []
    existing_metadatas = existing.get("metadatas") or []
    sources_to_ids: dict[str, set[str]] = {}
    for chunk_id, metadata in zip(existing_ids, existing_metadatas):
        source = (metadata or {}).get("source")
        if source:
            sources_to_ids.setdefault(str(source), set()).add(chunk_id)

    client = None  # Create the paid API client only if embeddings are needed.
    embedded_count = 0
    current_files = {path.name for path in pdf_files}
    for pdf_file in pdf_files:
        chunks = extract_pdf_passages(pdf_file)
        if not chunks:
            raise ValueError(
                f"{pdf_file.name} has no extractable text; a scanned PDF may need "
                "text extraction. No existing chunks for this file were removed."
            )

        current_ids = {chunk["id"] for chunk in chunks}
        previous_ids = sources_to_ids.get(pdf_file.name, set())
        new_chunks = [chunk for chunk in chunks if chunk["id"] not in previous_ids]
        for index in range(0, len(new_chunks), 24):
            batch = new_chunks[index:index + 24]
            if client is None:
                from backend.ai_client import create_client
                client = create_client()
            result = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=[chunk["text"] for chunk in batch],
            )
            returned = list(result.data)
            if len(returned) != len(batch):
                raise ValueError("Embedding response count does not match input passages.")
            if all(getattr(item, "index", None) is not None for item in returned):
                returned.sort(key=lambda item: item.index)
            collection.upsert(
                ids=[chunk["id"] for chunk in batch],
                documents=[chunk["text"] for chunk in batch],
                metadatas=[chunk["metadata"] for chunk in batch],
                embeddings=[item.embedding for item in returned],
            )
            embedded_count += len(batch)

        # Delete replaced chunks ONLY after new embeddings were stored.
        stale_ids = sorted(previous_ids - current_ids)
        if stale_ids:
            collection.delete(ids=stale_ids)

    # Never silently delete a prior source because its PDF was moved.
    # Prune only after the user explicitly opts in.
    if prune_missing_sources:
        for old_source, old_ids in sources_to_ids.items():
            if old_source not in current_files and old_ids:
                collection.delete(ids=sorted(old_ids))

    return len(pdf_files), embedded_count


def cosine_similarity(vector_a, vector_b) -> float:
    """Compute cosine independent of Chroma's distance metric.

    Chroma may return NumPy arrays, so avoid `if vector_a` truth checks.
    """
    if vector_a is None or vector_b is None:
        return -1.0
    if len(vector_a) == 0 or len(vector_a) != len(vector_b):
        return -1.0
    dot = sum(float(a) * float(b) for a, b in zip(vector_a, vector_b))
    norm_a = math.sqrt(sum(float(a) ** 2 for a in vector_a))
    norm_b = math.sqrt(sum(float(b) ** 2 for b in vector_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return -1.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def relevance_cutoff() -> float:
    """Optional override for evaluation, not a medically established threshold."""
    text = os.getenv("MEDBRIDGE_MIN_COSINE_SIMILARITY", "").strip()
    if not text:
        return DEFAULT_MIN_COSINE_SIMILARITY
    try:
        value = float(text)
    except ValueError as exc:
        raise ValueError("MEDBRIDGE_MIN_COSINE_SIMILARITY must be a number between 0 and 1.") from exc
    if not 0.0 <= value <= 1.0 or not math.isfinite(value):
        raise ValueError("MEDBRIDGE_MIN_COSINE_SIMILARITY must be between 0 and 1.")
    return value


def filter_relevant_passages(
    *,
    query_embedding,
    ids,
    documents,
    metadatas,
    stored_embeddings,
    threshold: float,
) -> list[dict[str, Any]]:
    """Return only matching passages; use new sequential citation IDs.

    `stored_embeddings` maps Chroma IDs to their original vector embeddings.
    This is tested with synthetic embeddings and makes no network calls.
    """
    filtered = []
    for item_id, document, metadata in zip(ids, documents, metadatas):
        score = cosine_similarity(query_embedding, stored_embeddings.get(item_id))
        if not document or score < threshold or is_retired((metadata or {}).get("source")):
            continue
        filtered.append({
            "text": document,
            "source": (metadata or {}).get("source", "Unknown document"),
            "page": (metadata or {}).get("page", "?"),
            "similarity": round(score, 4),
        })
    return [{"id": f"S{i}", **entry} for i, entry in enumerate(filtered, 1)]


def retrieve(question: str, *, count: int = 4) -> list[dict[str, Any]]:
    """Multilingual semantic search with an initial cosine similarity floor.

    The following text is NEVER a substitute for an answerability/medical review.
    """
    question = (question or "").strip()
    if not question:
        return []
    collection = get_collection()
    available = collection.count()
    if available == 0:
        return []

    from backend.ai_client import create_client
    client = create_client()
    query_embedding = client.embeddings.create(
        model=EMBEDDING_MODEL, input=question
    ).data[0].embedding

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(max(int(count), 1), available),
        include=["documents", "metadatas"],
        where=active_source_where(),  # remove retired BP material before ranking
    )
    ids = (results.get("ids") or [[]])[0]
    if not ids:
        return []
    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]

    # Fetch stored vectors by their IDs and recompute cosine directly. This
    # works regardless of Chroma collection distance/metric configuration.
    lookup = collection.get(ids=ids, include=["embeddings"])
    returned_ids = lookup.get("ids") or []
    vectors = lookup.get("embeddings")
    if vectors is None:
        return []
    stored_embeddings = {item_id: vectors[i] for i, item_id in enumerate(returned_ids)}
    return filter_relevant_passages(
        query_embedding=query_embedding,
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        stored_embeddings=stored_embeddings,
        threshold=relevance_cutoff(),
    )
