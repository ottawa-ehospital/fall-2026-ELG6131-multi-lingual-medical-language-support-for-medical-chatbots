"""Read-only local index diagnostic. Does not change documents, vectors, or API keys."""
from __future__ import annotations

import argparse
from collections import Counter
from rag_service.engine import (DOCUMENT_DIR, get_collection, EMBEDDING_MODEL,
                                cosine_similarity, relevance_cutoff)


def summarize():
    collection = get_collection()
    records = collection.get(include=["metadatas"])
    counts = Counter((metadata or {}).get("source", "Unknown")
                     for metadata in (records.get("metadatas") or []))
    pdfs = sorted(path.name for path in DOCUMENT_DIR.glob("*.pdf"))
    print("PDFs in rag_service/documents:", len(pdfs))
    for name in pdfs:
        print("  FILE:", name)
    print("Indexed passages:", collection.count())
    for name, count in sorted(counts.items()):
        suffix = " [PDF FILE MISSING]" if name not in pdfs else ""
        print(f"  INDEXED: {name} ({count} passages){suffix}")
    for name in sorted(set(pdfs) - set(counts)):
        print("  NOT INDEXED:", name)
    return collection


def query_debug(collection, question):
    if collection.count() == 0:
        print("No vectors available. Put the PDFs in documents and run ingestion.")
        return
    from backend.ai_client import create_client
    client = create_client()
    embedding = client.embeddings.create(model=EMBEDDING_MODEL, input=question).data[0].embedding
    results = collection.query(query_embeddings=[embedding],
                               n_results=min(4, collection.count()),
                               include=["documents", "metadatas"])
    ids = (results.get("ids") or [[]])[0]
    if not ids:
        print("No search candidates returned")
        return
    vectors = collection.get(ids=ids, include=["embeddings"])
    lookup = {key: value for key, value in zip(vectors.get("ids") or [], vectors.get("embeddings"))}
    print("Relevance cutoff:", relevance_cutoff())
    print("Search candidates (no document text shown):")
    for key, meta in zip(ids, (results.get("metadatas") or [[]])[0]):
        similarity = cosine_similarity(embedding, lookup.get(key))
        status = "passes cutoff" if similarity >= relevance_cutoff() else "below cutoff"
        print(f"  {(meta or {}).get('source', '?')}, page {(meta or {}).get('page', '?')}: cosine={similarity:.4f} ({status})")
    print("A passage above the cutoff can still fail the evidence-coverage check.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", help="Optional test question; requires one embedding API call")
    args = parser.parse_args()
    collection = summarize()
    if args.query:
        try:
            query_debug(collection, args.query)
        except Exception as exc:
            print("Query diagnostic failed:", type(exc).__name__, str(exc)[:160])
            raise SystemExit(1)


if __name__ == "__main__":
    main()
