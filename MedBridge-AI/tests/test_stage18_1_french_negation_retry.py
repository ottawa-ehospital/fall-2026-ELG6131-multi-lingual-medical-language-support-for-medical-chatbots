"""Stage 18.1 offline regression tests for conservative bilingual evidence recovery.

All cases are synthetic. No API requests or patient data are used.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from backend.chatbot import NO_EVIDENCE_MESSAGES, get_reply

FRENCH = "Peut-on avoir de l'hypertension sans symptômes ?"
ENGLISH = "Can someone have high blood pressure without symptoms?"
GENERAL = [{
    "id": "S1", "source": "AHA-HBP-Management-2026.pdf",
    "page": 1, "text": "General blood pressure information."
}]
SPECIFIC = [{
    "id": "S1", "source": "AHA-HBP-Management-2026.pdf",
    "page": 1, "text": "High blood pressure often causes no noticeable symptoms."
}]


class CrossLanguageEvidenceRetryTests(unittest.TestCase):
    def _run(self, gate_labels, translation=ENGLISH, outputs=None, question=FRENCH, language='French (Français)'):
        client = Mock()
        responses = outputs if outputs is not None else [
            "Oui. L'hypertension peut être présente sans symptômes. [S1]"
        ]
        client.responses.create.side_effect = [
            SimpleNamespace(output_text=answer) for answer in responses
        ]
        gate_mock = Mock(side_effect=gate_labels)
        retriever = Mock(side_effect=lambda q: GENERAL if q == FRENCH else SPECIFIC)
        with patch('backend.ai_client.create_client', return_value=client), \
             patch('rag_service.engine.retrieve', retriever), \
             patch('backend.chatbot.classify_evidence', gate_mock), \
             patch('backend.chatbot.translate_query_for_english_retrieval', return_value=translation) as translator:
            answer = get_reply(question, history=[], language=language)
        return answer, client, gate_mock, retriever, translator

    def test_french_negation_uses_english_retrieval_after_failed_evidence_gate(self):
        answer, client, gate, retrieve, translator = self._run(['UNSUPPORTED', 'SUPPORTED'])
        self.assertIn('sans symptômes', answer)
        self.assertIn('AHA-HBP-Management-2026.pdf', answer)
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual([call.args[0] for call in retrieve.call_args_list], [FRENCH, ENGLISH])
        self.assertEqual(gate.call_count, 2)
        self.assertIn('FAITHFUL ENGLISH SEARCH QUERY', gate.call_args_list[1].args[2])
        self.assertEqual(client.responses.create.call_count, 1)

    def test_second_evidence_gate_must_pass_before_answering(self):
        answer, client, gate, retrieve, translator = self._run(['UNSUPPORTED', 'UNSUPPORTED'])
        self.assertEqual(answer, NO_EVIDENCE_MESSAGES['French'])
        self.assertEqual(gate.call_count, 2)
        client.responses.create.assert_not_called()

    def test_failed_or_unfaithful_translation_never_bypasses_gate(self):
        answer, client, gate, retrieve, translator = self._run(['UNSUPPORTED'], translation=None)
        self.assertEqual(answer, NO_EVIDENCE_MESSAGES['French'])
        self.assertEqual(gate.call_count, 1)
        self.assertEqual(retrieve.call_count, 1)
        client.responses.create.assert_not_called()

    def test_identical_retrieved_evidence_does_not_repeatedly_query_gate(self):
        client = Mock()
        gate = Mock(return_value="UNSUPPORTED")
        retrieve = Mock(return_value=GENERAL)
        with patch('backend.ai_client.create_client', return_value=client), \
             patch('rag_service.engine.retrieve', retrieve), \
             patch('backend.chatbot.classify_evidence', gate), \
             patch('backend.chatbot.translate_query_for_english_retrieval', return_value=ENGLISH):
            answer = get_reply(FRENCH, language='French (Français)')
        self.assertEqual(answer, NO_EVIDENCE_MESSAGES['French'])
        self.assertEqual(retrieve.call_count, 2)
        self.assertEqual(gate.call_count, 1)
        client.responses.create.assert_not_called()

    def test_supported_gate_does_not_spend_extra_translation_call(self):
        answer, client, gate, retrieve, translator = self._run(['SUPPORTED'])
        self.assertIn('Sources cited', answer)
        translator.assert_not_called()
        self.assertEqual(gate.call_count, 1)
        self.assertEqual(retrieve.call_count, 1)

    def test_no_citation_answer_retries_once_and_needs_valid_source(self):
        answer, client, gate, retrieve, translator = self._run(
            ['SUPPORTED'],
            outputs=["Oui, l'hypertension est parfois sans symptômes.",
                     "Oui, l'hypertension peut survenir sans symptômes. [S1]"])
        self.assertIn('[S1]', answer)
        self.assertEqual(client.responses.create.call_count, 2)
        self.assertIn('FINAL RESPONSE QUALITY',
                      client.responses.create.call_args_list[1].kwargs['instructions'])

    def test_uncited_both_times_still_refused(self):
        answer, client, gate, retrieve, translator = self._run(
            ['SUPPORTED'], outputs=["Oui, peut être silencieuse.", "Oui, souvent silencieuse."])
        self.assertEqual(answer, NO_EVIDENCE_MESSAGES['French'])
        self.assertEqual(client.responses.create.call_count, 2)

    def test_urgent_gate_is_not_reinterpreted_by_translation(self):
        answer, client, gate, retrieve, translator = self._run(['URGENT'])
        self.assertIn('urgence', answer)
        translator.assert_not_called()
        client.responses.create.assert_not_called()


if __name__ == '__main__':
    unittest.main()
