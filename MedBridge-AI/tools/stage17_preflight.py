"""Read-only check that the 2025 AHA chart is present and indexed.

Does not print document content or credentials. No OpenAI API calls.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path

from rag_service.source_policy import CURRENT_BP_PDF, RETIRED_SOURCES


def inspect_index(root: Path, collection) -> tuple[bool, dict[str,int]]:
    """Return readiness and stored passage counts, using metadata only."""
    stored = collection.get(include=["metadatas"])
    counts = Counter((meta or {}).get("source", "unknown") for meta in (stored.get("metadatas") or []))
    pdf_exists = (root / "rag_service" / "documents" / CURRENT_BP_PDF).exists()
    ready = bool(pdf_exists and counts.get(CURRENT_BP_PDF, 0) > 0)
    return ready, dict(counts)


def main() -> int:
    from rag_service.engine import PROJECT_ROOT, get_collection
    try:
        ready, sources = inspect_index(PROJECT_ROOT, get_collection())
    except (ImportError, ValueError, RuntimeError, OSError) as e:
        print("Preflight could not read ChromaDB:", type(e).__name__)
        return 2
    print("MedBridge-AI Stage 17 — source freshness preflight")
    for source, count in sorted(sources.items()):
        state = "RETIRED (not returned by new retrieval code)" if source in RETIRED_SOURCES else "indexed"
        print(f"  {source}: {count} passages — {state}")
    if ready:
        print(f"READY: {CURRENT_BP_PDF} exists and has indexed passages.")
        print("Still verify PDF contents and citation quality in live tests.")
        return 0
    print(f"NOT READY: {CURRENT_BP_PDF} is missing from documents or not indexed.")
    print("Download the official 2025 AHA chart, save it under that filename, then run: ")
    print(r"  .\.venv\Scripts\python.exe -m rag_service.ingest")
    print("Do not rely on the retired blood-pressure document for current classification.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
