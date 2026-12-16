"""Offline checks: NO API key, network, or database is needed.

Run from the project root with: python -m unittest discover -s tests -p 'test_*.py' -v
"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace, ModuleType
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.chatbot import (
    EVIDENCE_GATE_INSTRUCTIONS,
    get_reply,
    NO_EVIDENCE_MESSAGES,
    build_instructions,
    cited_passages,
    classify_evidence,
    format_sourced_answer,
    selected_language,
)
from rag_service.engine import cosine_similarity, filter_relevant_passages, relevance_cutoff

PASSAGES = [
    {"id": "S1", "source": "example.pdf", "page": 1,
     "text": "High blood pressure often has no symptoms."},
    {"id": "S2", "source": "example.pdf", "page": 2,
     "text": "Lifestyle changes can help manage blood pressure."},
]


class RelevanceAndCitationTests(unittest.TestCase):
    def test_cosine_similarity(self):
        self.assertAlmostEqual(cosine_similarity([3, 0], [10, 0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0.0)
        self.assertEqual(cosine_similarity([0, 0], [1, 2]), -1)

    def test_cutoff_default_valid(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertGreater(relevance_cutoff(), 0)
            self.assertLess(relevance_cutoff(), 1)

    def test_only_relevant_passages_returned(self):
        matched = filter_relevant_passages(
            query_embedding=[1.0, 0.0], ids=["doc1", "doc2"],
            documents=["About hypertension", "About bananas"],
            metadatas=[{"source": "bp.pdf", "page": 1},
                       {"source": "food.pdf", "page": 2}],
            stored_embeddings={"doc1": [0.9, 0.1], "doc2": [0.0, 1.0]},
            threshold=0.42,
        )
        self.assertEqual([p["source"] for p in matched], ["bp.pdf"])
        self.assertEqual(matched[0]["id"], "S1")

    def test_valid_citation_only_shows_cited_source(self):
        result = format_sourced_answer("It often has no symptoms. [S1]", PASSAGES, "English")
        self.assertIn("example.pdf, p. 1", result)
        self.assertNotIn("example.pdf, p. 2", result)

    def test_missing_or_invented_citation_fails_closed(self):
        for answer in ("It often has no symptoms.", "Answer [S99]"):
            self.assertEqual(format_sourced_answer(answer, PASSAGES, "English"),
                             NO_EVIDENCE_MESSAGES["English"])

    def test_gate_invalid_label_fails_closed(self):
        responses = SimpleNamespace(create=lambda **kwargs: SimpleNamespace(output_text="maybe"))
        client = SimpleNamespace(responses=responses)
        self.assertEqual(classify_evidence(client, "mock-model", "Question", PASSAGES), "UNSUPPORTED")

    def test_gate_supported_and_minimal_output(self):
        calls = []
        def fake_create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(output_text="SUPPORTED")
        client = SimpleNamespace(responses=SimpleNamespace(create=fake_create))
        self.assertEqual(classify_evidence(client, "mock-model", "What is BP?", PASSAGES), "SUPPORTED")
        self.assertEqual(calls[0]["store"], False)
        self.assertIn("QUESTION", calls[0]["input"])

    def test_four_languages_have_safe_fallbacks(self):
        for language in ["English", "Arabic", "French", "Spanish"]:
            self.assertTrue(NO_EVIDENCE_MESSAGES[language])

    def test_unsupported_query_is_blocked_before_generation(self):
        fake_ai = ModuleType("backend.ai_client")
        fake_ai.APISetupError = type("APISetupError", (Exception,), {})
        fake_ai.MODEL = "test-model"
        calls = []
        def create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(output_text="UNSUPPORTED")
        fake_ai.create_client = lambda: SimpleNamespace(
            responses=SimpleNamespace(create=create)
        )
        fake_openai = ModuleType("openai")
        for error_type in ("APIConnectionError", "APIStatusError", "AuthenticationError", "OpenAIError", "RateLimitError"):
            setattr(fake_openai, error_type, type(error_type, (Exception,), {}))
        with patch.dict(sys.modules, {"backend.ai_client": fake_ai, "openai": fake_openai}), \
             patch("rag_service.engine.retrieve", return_value=PASSAGES):
            result = get_reply("What malaria dose should I take?", language="English")
        self.assertEqual(result, NO_EVIDENCE_MESSAGES["English"])
        self.assertEqual(len(calls), 1)

    def test_supported_query_only_displays_cited_page(self):
        fake_ai = ModuleType("backend.ai_client")
        fake_ai.APISetupError = type("APISetupError", (Exception,), {})
        fake_ai.MODEL = "test-model"
        outputs = iter(["SUPPORTED", "High blood pressure may have no symptoms. [S1]"])
        fake_ai.create_client = lambda: SimpleNamespace(
            responses=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(output_text=next(outputs)))
        )
        fake_openai = ModuleType("openai")
        for error_type in ("APIConnectionError", "APIStatusError", "AuthenticationError", "OpenAIError", "RateLimitError"):
            setattr(fake_openai, error_type, type(error_type, (Exception,), {}))
        with patch.dict(sys.modules, {"backend.ai_client": fake_ai, "openai": fake_openai}), \
             patch("rag_service.engine.retrieve", return_value=PASSAGES):
            result = get_reply("What is high blood pressure?", language="English")
        self.assertIn("[S1]", result)
        self.assertIn("example.pdf, p. 1", result)
        self.assertNotIn("example.pdf, p. 2", result)

    def test_previous_interface_contract_retained(self):
        self.assertEqual(selected_language("Spanish (Español)"), "Spanish")
        self.assertIn("Respond in: French", build_instructions("French (Français)", None, []))
        self.assertIn("[S1]", build_instructions("Arabic (العربية)", None, PASSAGES))


if __name__ == "__main__":
    unittest.main()
