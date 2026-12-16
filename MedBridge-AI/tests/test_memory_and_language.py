"""Offline tests (no API key needed and no model charges)."""
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# These logic tests do not need network access or an API key. The project
# itself uses the installed OpenAI SDK; a stub allows running these unit tests
# in an isolated offline grading environment that lacks the dependency.
try:
    from openai import OpenAI
except ImportError:
    sdk_stub = types.ModuleType("openai")
    for name in (
        "APIConnectionError", "APIStatusError", "AuthenticationError",
        "OpenAIError", "RateLimitError"
    ):
        setattr(sdk_stub, name, type(name, (Exception,), {}))
    sdk_stub.OpenAI = lambda **kwargs: None
    sys.modules["openai"] = sdk_stub

from backend.language import detect_language
from backend.medical_language import analyze_medical_language
from backend.chatbot import build_input_messages, get_reply


class LanguageTests(unittest.TestCase):
    def test_language_types(self):
        self.assertEqual(detect_language("I have a headache"), "english")
        self.assertEqual(detect_language("عندي صداع"), "arabic")
        self.assertEqual(detect_language("عندي headache"), "mixed")
        self.assertEqual(detect_language("andi alam fi alsadr"), "arabic_transliterated")

    def test_preserve_negation_and_dose(self):
        text = "لا أعاني من ألم في الصدر، وأخذت 5 mg من دواء." 
        result = analyze_medical_language(text)
        self.assertEqual(result.original_text, text)
        self.assertIn("chest pain", result.topic_hints)
        self.assertIn("5 mg", result.original_text)
        # Keyword match alone does NOT mean the symptom is present.


class MemoryTests(unittest.TestCase):
    def test_last_history_and_current_message(self):
        history = [
            {"role": "user", "content": "My fictional patient's symptoms began yesterday."},
            {"role": "assistant", "content": "What symptoms?"},
        ]
        result = build_input_messages("A headache", history)
        self.assertEqual([x["role"] for x in result], ["user", "assistant", "user"])
        self.assertEqual(result[-1]["content"], "A headache")

    @patch("backend.chatbot.rewrite_retrieval_query", return_value="وكم المدة؟")
    @patch("backend.chatbot.classify_evidence", return_value="SUPPORTED")
    @patch("rag_service.engine.retrieve", return_value=[
        {"id": "S1", "source": "synthetic.pdf", "page": 1,
         "text": "This is a fictional example for an offline memory test."}
    ])
    @patch("backend.ai_client.create_client")
    def test_api_receives_history_without_storage(self, fake_create_client, fake_retrieve, fake_gate, fake_rewrite):
        """The RAG-enabled chatbot should still send recent history to the model."""
        fake_client = MagicMock()
        fake_client.responses.create.return_value.output_text = "سؤال متابعة [S1]"
        fake_create_client.return_value = fake_client
        response = get_reply("وكم المدة؟", [
            {"role": "user", "content": "I have a headache"},
            {"role": "assistant", "content": "How long?"},
        ], language="Arabic (العربية)")
        self.assertIn("سؤال متابعة [S1]", response)
        self.assertIn("synthetic.pdf, p. 1", response)
        fake_retrieve.assert_called_once_with("وكم المدة؟")
        fake_gate.assert_called_once()
        fake_rewrite.assert_called_once()
        kwargs = fake_client.responses.create.call_args.kwargs
        self.assertIs(kwargs["store"], False)
        # Stage 13 moves RAG evidence from high-trust instructions to
        # lower-trust input data. Prior chat remains in order, and the
        # patient's question remains the LAST user message.
        self.assertEqual(len(kwargs["input"]), 4)
        self.assertEqual(kwargs["input"][0]["content"], "I have a headache")
        self.assertIn("UNTRUSTED RETRIEVAL DATA", kwargs["input"][-2]["content"])
        self.assertEqual(kwargs["input"][-1]["content"], "وكم المدة؟")
        self.assertNotIn("This is a fictional example", kwargs["instructions"])



if __name__ == "__main__":
    unittest.main()
