"""Offline Stage 7.2 tests for safe multilingual->English retrieval fallback."""
import unittest
from unittest.mock import patch, MagicMock, call
from types import SimpleNamespace

from backend.chatbot import (
    _canonical_number, _safe_translation, translate_query_for_english_retrieval,
    get_reply, NO_EVIDENCE_MESSAGES,
)

DOC = [{"id": "S1", "text": "High blood pressure is persistently elevated blood pressure.",
        "source": "WES09-DASH-HBP.pdf", "page": 1}]


class CrossLanguageRetrievalTests(unittest.TestCase):
    def test_translate_preserves_french_meaning(self):
        self.assertTrue(_safe_translation(
            "Qu'est-ce que l'hypertension artérielle ?", "What is high blood pressure?"))

    def test_arabic_what_does_not_count_as_negation(self):
        self.assertTrue(_safe_translation("ما هو ارتفاع ضغط الدم؟", "What is high blood pressure?"))

    def test_negation_must_survive_translation(self):
        self.assertFalse(_safe_translation(
            "Je n'ai pas de symptômes.", "I have symptoms."))
        self.assertTrue(_safe_translation(
            "Je n'ai pas de symptômes.", "I do not have symptoms."))
        self.assertFalse(_safe_translation(
            "No tengo síntomas.", "I have symptoms."))
        self.assertFalse(_safe_translation(
            "Tengo síntomas.", "I do not have symptoms."))
        self.assertTrue(_safe_translation(
            "مش عندي صداع.", "I do not have a headache."))
        self.assertTrue(_safe_translation(
            "ما في ألم", "There is no pain"))
        self.assertFalse(_safe_translation(
            "ما في ألم", "There is pain"))

    def test_reject_changed_dose_and_units(self):
        self.assertFalse(_safe_translation(
            "Tengo 5 mg.", "I have 50 mg."))
        self.assertFalse(_safe_translation(
            "Tengo 5 mg.", "I have 5 ml."))
        self.assertTrue(_safe_translation(
            "Tengo 2,5 mg.", "I have 2.5 mg."))
        self.assertTrue(_safe_translation(
            "جرعة ٥ mg", "Dose 5 mg"))
        self.assertFalse(_safe_translation(
            "جرعة ٥ mg", "Dose 5 mg and 2 ml"))

    def test_reject_malformed_outputs(self):
        for invalid in ("", "CANNOT_TRANSLATE", "```abc```", "what?\nmore", '{"query": "x"}'):
            self.assertFalse(_safe_translation("que es?", invalid), invalid)

    def test_no_translation_for_english_question(self):
        client = SimpleNamespace(responses=MagicMock())
        self.assertIsNone(translate_query_for_english_retrieval(
            client, "test-model", "What is high blood pressure?"))
        client.responses.create.assert_not_called()

    def test_translation_failure_returns_none(self):
        client = SimpleNamespace(responses=MagicMock())
        client.responses.create.return_value = SimpleNamespace(output_text="CANNOT_TRANSLATE")
        self.assertIsNone(translate_query_for_english_retrieval(
            client, "test-model", "Qu'est-ce que l'hypertension artérielle ?"))

    @patch("backend.chatbot._answer_response", return_value="L'hypertension est une élévation persistante. [S1]")
    @patch("backend.chatbot.classify_evidence", return_value="SUPPORTED")
    @patch("rag_service.engine.retrieve", side_effect=[[], DOC])
    @patch("backend.ai_client.create_client")
    def test_french_fallback_uses_english_search_and_preserves_original(
            self, mock_client, mock_retrieve, mock_gate, mock_answer):
        client = mock_client.return_value
        client.responses.create.return_value = SimpleNamespace(
            output_text="What is high blood pressure?")
        original="Qu'est-ce que l'hypertension artérielle ?"
        output=get_reply(original, history=[], language="French (Français)")
        self.assertIn("WES09-DASH-HBP.pdf", output)
        self.assertIn("L'hypertension", output)
        self.assertEqual(mock_retrieve.call_args_list,
                         [call(original), call("What is high blood pressure?")])
        self.assertIn(original, mock_gate.call_args.args[2])
        self.assertIn("What is high blood pressure?", mock_gate.call_args.args[2])
        self.assertEqual(mock_answer.call_args.args[3][-1]["content"], original)
        self.assertIn("Respond in: French.", mock_answer.call_args.args[2])

    @patch("backend.chatbot._answer_response", return_value="Presión arterial alta. [S1]")
    @patch("backend.chatbot.classify_evidence", return_value="SUPPORTED")
    @patch("rag_service.engine.retrieve", side_effect=[[], DOC])
    @patch("backend.ai_client.create_client")
    def test_spanish_fallback_works(self, client, retrieve, gate, answer):
        client.return_value.responses.create.return_value = SimpleNamespace(
            output_text="What is high blood pressure?")
        output=get_reply("¿Qué es la presión arterial alta?", language="English")
        self.assertIn("Presión arterial", output)
        self.assertIn("Respond in: Spanish.", answer.call_args.args[2])

    @patch("backend.chatbot.classify_evidence", return_value="UNSUPPORTED")
    @patch("rag_service.engine.retrieve", side_effect=[[], []])
    @patch("backend.ai_client.create_client")
    def test_unanswered_query_still_refused(self, client, retrieve, gate):
        client.return_value.responses.create.return_value = SimpleNamespace(
            output_text="What is the recommended treatment for malaria?")
        output=get_reply("¿Cuál es el tratamiento recomendado para la malaria?", language="Spanish (Español)")
        self.assertEqual(output, NO_EVIDENCE_MESSAGES["Spanish"])
        self.assertEqual(retrieve.call_count, 2)

    @patch("backend.chatbot.classify_evidence", return_value="SUPPORTED")
    @patch("rag_service.engine.retrieve", return_value=DOC)
    @patch("backend.ai_client.create_client")
    @patch("backend.chatbot._answer_response", return_value="Une réponse. [S1]")
    def test_no_extra_translation_when_original_retrieval_passes(
            self, answer, client, retrieve, gate):
        output=get_reply("Qu'est-ce que l'hypertension artérielle ?", language="French (Français)")
        self.assertIn("WES09-DASH-HBP.pdf", output)
        retrieve.assert_called_once()
        client.return_value.responses.create.assert_not_called()

if __name__=='__main__': unittest.main()
