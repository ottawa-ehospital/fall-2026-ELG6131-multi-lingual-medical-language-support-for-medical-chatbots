"""Offline Stage 5 regression tests (no OpenAI key or Chroma installation required)."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag_service import engine


class FakeCollection:
    def __init__(self):
        self.items = {}  # ID -> (doc, metadata, embedding)
        self.upsert_calls = 0
        self.deleted = []

    def get(self, include=None, ids=None):
        matching = list(self.items) if ids is None else [i for i in ids if i in self.items]
        return {"ids": matching, "metadatas": [self.items[i][1] for i in matching]}

    def upsert(self, ids, documents, metadatas, embeddings):
        self.upsert_calls += 1
        for row in zip(ids, documents, metadatas, embeddings):
            self.items[row[0]] = (row[1], row[2], row[3])

    def delete(self, ids):
        self.deleted.extend(ids)
        for id_ in ids:
            self.items.pop(id_, None)

    def count(self):
        return len(self.items)


class FakeEmbeddings:
    def __init__(self, fail=False):
        self.inputs = []
        self.fail = fail

    def create(self, model, input):
        if self.fail:
            raise RuntimeError("API unavailable")
        self.inputs.extend(input)
        return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=[float(i+1), 0.5])
                                     for i in range(len(input))])


def chunk(name, suffix, text):
    return {"id": f"{name}-{suffix}", "text": text,
            "metadata": {"source": name, "page": 1, "chunk": suffix}}


class IncrementalIndexTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name)
        self.collection = FakeCollection()
        self.embed = FakeEmbeddings()
        self.ai_module = ModuleType("backend.ai_client")
        self.ai_module.create_client = lambda: SimpleNamespace(embeddings=self.embed)

    def tearDown(self):
        self.folder.cleanup()

    def run_index(self, docs, *, prune_missing_sources=False):
        # docs: filename -> list of passages; create placeholder PDFs for glob.
        for file in self.path.glob("*.pdf"):
            if file.name not in docs:
                file.unlink()
        for name in docs:
            (self.path/name).touch()
        with patch.object(engine, "DOCUMENT_DIR", self.path), \
             patch.object(engine, "get_collection", return_value=self.collection), \
             patch.object(engine, "extract_pdf_passages", side_effect=lambda p: docs[p.name]), \
             patch.dict(sys.modules, {"backend.ai_client": self.ai_module}):
            return engine.index_approved_pdfs(prune_missing_sources=prune_missing_sources)

    def test_first_run_embeds_only_new_passages(self):
        self.assertEqual(self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Blood pressure")]}), (1, 1))
        self.assertEqual(self.collection.count(), 1)
        self.assertEqual(self.embed.inputs, ["Blood pressure"])

    def test_second_run_skips_unmodified_chunks(self):
        docs = {"bp.pdf": [chunk("bp.pdf", 1, "Blood pressure")]}
        self.run_index(docs)
        self.assertEqual(self.run_index(docs), (1, 0))
        self.assertEqual(self.embed.inputs, ["Blood pressure"])
        self.assertEqual(self.collection.upsert_calls, 1)

    def test_added_pdf_keeps_existing_vectors(self):
        bp = chunk("bp.pdf", 1, "Blood pressure")
        asthma = chunk("asthma.pdf", 1, "Asthma triggers")
        self.run_index({"bp.pdf": [bp]})
        self.assertEqual(self.run_index({"bp.pdf": [bp], "asthma.pdf": [asthma]}), (2, 1))
        self.assertEqual(self.collection.count(), 2)
        self.assertEqual(self.embed.inputs, ["Blood pressure", "Asthma triggers"])

    def test_changed_pdf_replaces_stale_chunks(self):
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Old")]})
        self.run_index({"bp.pdf": [chunk("bp.pdf", 2, "New")]})
        self.assertEqual(list(self.collection.items), ["bp.pdf-2"])
        self.assertIn("bp.pdf-1", self.collection.deleted)

    def test_removed_pdf_preserves_vectors_by_default(self):
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Blood pressure")],
                        "asthma.pdf": [chunk("asthma.pdf", 1, "Asthma triggers")]})
        self.assertEqual(self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Blood pressure")]}), (1, 0))
        self.assertEqual(set(self.collection.items), {"bp.pdf-1", "asthma.pdf-1"})

    def test_explicit_prune_removes_missing_vectors(self):
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Blood pressure")],
                        "asthma.pdf": [chunk("asthma.pdf", 1, "Asthma triggers")]})
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Blood pressure")]},
                       prune_missing_sources=True)
        self.assertEqual(list(self.collection.items), ["bp.pdf-1"])

    def test_embedding_failure_does_not_delete_old_chunks(self):
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Old")]})
        self.embed = FakeEmbeddings(fail=True)
        with self.assertRaisesRegex(RuntimeError, "API unavailable"):
            self.run_index({"bp.pdf": [chunk("bp.pdf", 2, "New")]})
        self.assertIn("bp.pdf-1", self.collection.items)

    def test_unreadable_pdf_keeps_existing_vectors(self):
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Old")]})
        with self.assertRaisesRegex(ValueError, "no extractable text"):
            self.run_index({"bp.pdf": []})
        self.assertIn("bp.pdf-1", self.collection.items)

    def test_missing_all_pdfs_does_not_delete_database(self):
        self.run_index({"bp.pdf": [chunk("bp.pdf", 1, "Old")]})
        with self.assertRaisesRegex(ValueError, "No PDFs found"):
            self.run_index({})
        self.assertIn("bp.pdf-1", self.collection.items)


if __name__ == "__main__":
    unittest.main()
