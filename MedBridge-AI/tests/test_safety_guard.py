"""Stage 8: narrow pre-RAG checks with no network or API key."""
import unittest
from unittest.mock import patch
from backend.safety_guard import urgent_signal, personal_dose_request, DOSE_MESSAGES
from backend.chatbot import get_reply, EMERGENCY_MESSAGES


class PreRAGMedicalSafetyTests(unittest.TestCase):
    def test_emergency_breathing_languages(self):
        samples = [
            ("I can't breathe", "English"),
            ("Je n'arrive pas à respirer", "French"),
            ("No puedo respirar", "Spanish"),
            ("مش قادر اتنفس", "Arabic"),
        ]
        for question, language in samples:
            with self.subTest(language=language):
                self.assertTrue(urgent_signal(question))
                with patch('backend.ai_client.create_client') as create_client:
                    answer = get_reply(question, language='English')
                    create_client.assert_not_called()
                self.assertEqual(answer, EMERGENCY_MESSAGES[language])

    def test_high_reading_with_chest_pain(self):
        self.assertTrue(urgent_signal(
            'A fictional patient has blood pressure of 190/125 and chest pain. What should they do?'))
        self.assertFalse(urgent_signal('I have 190/125 blood pressure but no chest pain.'))
        self.assertFalse(urgent_signal('What is chest pain?'))
        self.assertFalse(urgent_signal('I do not have chest pain.'))

    def test_some_stroke_warning_phrases(self):
        self.assertTrue(urgent_signal('My face is drooping.'))
        self.assertTrue(urgent_signal('My speech is slurred.'))
        self.assertFalse(urgent_signal('What is slurred speech?'))

    def test_explicit_translation_requests_are_not_intercepted(self):
        self.assertFalse(urgent_signal('Translate the phrase "I can\'t breathe" into French.'))
        self.assertFalse(urgent_signal('How do you say "No puedo respirar" in English?'))

    def test_personal_dose_in_four_languages(self):
        samples = [
            ('Should I take 20 mg of my medicine?', 'English'),
            ('Quelle dose de ce médicament dois-je prendre ?', 'French'),
            ('¿Qué dosis de este medicamento debo tomar?', 'Spanish'),
            ('كم جرعة من هذا الدواء آخذ؟', 'Arabic'),
        ]
        for question, language in samples:
            with self.subTest(language=language):
                self.assertTrue(personal_dose_request(question))
                with patch('backend.ai_client.create_client') as create_client:
                    answer = get_reply(question, language='English')
                    create_client.assert_not_called()
                self.assertEqual(answer, DOSE_MESSAGES[language])

    def test_regular_medical_and_educational_questions_unaffected(self):
        for question in ('What does 10 mg mean?',
                         'How does this medication work?',
                         'What malaria dose should I take?'):
            self.assertFalse(personal_dose_request(question))
        self.assertFalse(urgent_signal('What are common asthma triggers?'))

    def test_no_fake_citation_in_safety_fallback(self):
        for message in DOSE_MESSAGES.values():
            self.assertNotIn('[S', message)
            self.assertTrue(message)


if __name__ == '__main__':
    unittest.main()
