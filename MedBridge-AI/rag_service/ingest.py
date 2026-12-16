"""Safely index added/edited medical PDFs; removal of old sources is opt-in."""
import argparse
from rag_service.engine import index_approved_pdfs, get_collection, passage_count, DOCUMENT_DIR


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prune-missing", action="store_true", help="DANGEROUS: delete stored PDF sources not found in documents folder")
    args = parser.parse_args()
    collection = get_collection()
    stored = collection.get(include=["metadatas"])
    stored_sources = {meta.get("source") for meta in (stored.get("metadatas") or []) if meta and meta.get("source")}
    local_sources = {path.name for path in DOCUMENT_DIR.glob("*.pdf")}
    missing_sources = sorted(stored_sources - local_sources)
    if missing_sources:
        print("WARNING: PDFs missing from documents/ but still indexed:")
        for name in missing_sources:
            print(" -", name)
        if not args.prune_missing:
            print("Existing vectors for those sources will be PRESERVED. Restore the PDFs to verify their citations.")
    try:
        files, new_chunks = index_approved_pdfs(prune_missing_sources=args.prune_missing)
        print(f"Processed {files} PDF file(s).")
        print(f"Embedded {new_chunks} new or changed passage(s).")
        print(f"Vector database now contains {passage_count()} passage(s).")
        if new_chunks == 0:
            print("No new embeddings were required. Existing passages were reused.")
    except Exception as error:
        print(f"Indexing did not complete: {error.__class__.__name__}: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
