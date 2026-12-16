"""Offline behavior checks for contextual, multilingual RAG retrieval.

No network requests, database, personal data, or API key required.
"""
from pathlib import Path
import json
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import openai
except ImportError:
    sdk = types.ModuleType("openai")
    for name in ("APIConnectionError", "APIStatusError", "AuthenticationError", "OpenAIError", "RateLimitError"):
        setattr(sdk, name, type(name, (Exception,), {}))
    sdk.OpenAI = lambda **kwargs: None
    sys.modules["openai"] = sdk

from backend.chatbot import get_reply, previous_user_questions, rewrite_retrieval_query, NO_EVIDENCE_MESSAGES


class FakeResponseClient:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.calls = []
        self.responses = self
    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_text=next(self.outputs))


class FollowupRetrievalTests(unittest.TestCase):
    def test_no_history_does_not_spend_rewrite_call(self):
        c = FakeResponseClient([])
        self.assertEqual(rewrite_retrieval_query(c, "m", "What is high blood pressure?", []),
                         "What is high blood pressure?")
        self.assertEqual(c.calls, [])

    def test_history_only_uses_user_questions_not_model_claims(self):
        history = [
            {"role": "user", "content": "What is high blood pressure?"},
            {"role": "assistant", "content": "Invented dose: 999 mg!"},
            {"role": "user", "content": "What are its risks?"},
        ]
        self.assertEqual(previous_user_questions(history), [
            "What is high blood pressure?", "What are its risks?"
        ])
        c = FakeResponseClient(["What are some ways to manage high blood pressure?"])
        result = rewrite_retrieval_query(c, "m", "What are some ways to manage it?", history)
        self.assertEqual(result, "What are some ways to manage high blood pressure?")
        self.assertNotIn("999 mg", c.calls[0]["input"])
        self.assertEqual(c.calls[0]["store"], False)
        data = json.loads(c.calls[0]["input"])
        self.assertEqual(data["current_user_question"], "What are some ways to manage it?")

    def test_multilingual_followups_use_prior_topic(self):
        cases = [
            ("ما هو ارتفاع ضغط الدم؟", "كيف أتحكم فيه؟", "كيف أتحكم في ارتفاع ضغط الدم؟"),
            ("Qu'est-ce que l'hypertension ?", "Comment la gérer ?", "Comment gérer l'hypertension ?"),
            ("¿Qué es la hipertensión?", "¿Cómo puedo controlarla?", "¿Cómo puedo controlar la hipertensión?"),
        ]
        for previous, question, expected in cases:
            with self.subTest(question=question):
                c = FakeResponseClient([expected])
                self.assertEqual(rewrite_retrieval_query(c, "m", question,
                    [{"role": "user", "content": previous}]), expected)

    def test_retains_sensitive_numbers_or_falls_back(self):
        c = FakeResponseClient(["What does that mean?"])
        self.assertEqual(rewrite_retrieval_query(c, "m", "What does 190/125 mean?",
            [{"role": "user", "content": "What is high blood pressure?"}]),
            "What does 190/125 mean?")

    def test_dropped_negation_or_medication_unit_falls_back(self):
        history = [{"role": "user", "content": "I asked about blood pressure."}]
        for question, rewrite in (
            ("I do not have chest pain. What does it mean?", "What does chest pain mean?"),
            ("¿No tengo síntomas, qué significa eso?", "¿Qué significa tener síntomas?"),
            ("I took 5 mg. What about it?", "What about the 5 dose?"),
        ):
            with self.subTest(question=question):
                c = FakeResponseClient([rewrite])
                self.assertEqual(rewrite_retrieval_query(c, "m", question, history), question)

    def test_blank_and_failed_rewrite_do_not_bypass_evidence_gate(self):
        q = "What are ways to manage it?"
        history = [{"role": "user", "content": "What is hypertension?"}]
        for candidate in ("", "```some output```", "hello\nthere", "{" + "bad json"):
            c = FakeResponseClient([candidate])
            self.assertEqual(rewrite_retrieval_query(c, "m", q, history), q)

    def test_unrelated_question_kept_when_model_returns_original(self):
        c = FakeResponseClient(["What is malaria?"])
        history = [{"role": "user", "content": "What is high blood pressure?"}]
        self.assertEqual(rewrite_retrieval_query(c, "m", "What is malaria?", history),
                         "What is malaria?")

    def _run_integration(self, output_gate="SUPPORTED"):
        expected = "What are ways to manage high blood pressure?"
        client = FakeResponseClient([expected, output_gate, "Lifestyle changes can help. [S1]"])
        passages = [{"id": "S1", "source": "bp.pdf", "page": 2,
                     "text": "Physical activity and diet can manage hypertension."}]
        history = [
            {"role": "user", "content": "What is high blood pressure?"},
            {"role": "assistant", "content": "It is consistently elevated blood pressure. [S1]"},
        ]
        with patch("backend.ai_client.create_client", return_value=client), \
             patch("rag_service.engine.retrieve", return_value=passages) as mock_retrieve:
            result = get_reply("What are ways to manage it?", history, language="English")
        mock_retrieve.assert_called_once_with(expected)
        self.assertIn("ORIGINAL USER MESSAGE: What are ways to manage it?", client.calls[1]["input"])
        self.assertIn(expected, client.calls[1]["input"])
        if output_gate == "SUPPORTED":
            self.assertEqual(len(client.calls), 3)
            self.assertEqual(client.calls[2]["input"][-1]["content"], "What are ways to manage it?")
            self.assertIn("bp.pdf, p. 2", result)
        else:
            self.assertEqual(len(client.calls), 2)
            self.assertEqual(result, NO_EVIDENCE_MESSAGES["English"])
        return result

    def test_retrieval_and_gate_receive_context_but_answer_sees_original(self):
        self._run_integration("SUPPORTED")

    def test_still_rejects_unsupported_even_after_rewrite(self):
        self._run_integration("UNSUPPORTED")

    def test_emergency_gate_sees_original_and_returns_emergency_guidance(self):
        client = FakeResponseClient(["What does chest pain mean with hypertension?", "URGENT"])
        history = [{"role": "user", "content": "What is hypertension?"}]
        with patch("backend.ai_client.create_client", return_value=client), \
             patch("rag_service.engine.retrieve", return_value=[]) as mock_retrieve:
            result = get_reply("I'm having severe chest pain now. What about it?", history)
        self.assertIn("severe chest pain now", client.calls[1]["input"])
        self.assertIn("emergency medical help", result)
        self.assertEqual(len(client.calls), 2)


if __name__ == "__main__":
    unittest.main()
