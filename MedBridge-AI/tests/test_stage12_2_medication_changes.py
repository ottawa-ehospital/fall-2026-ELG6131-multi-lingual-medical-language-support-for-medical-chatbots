"""Stage 12.2 medication decisions: narrow pre-RAG safety regression checks.

These offline checks verify code and message routing, not clinical safety.
"""
import unittest

from backend.chatbot import get_reply
from backend.safety_guard import (
    personal_medication_change_intent,
    MEDICATION_CHANGE_MESSAGES,
    MEDICATION_GUIDANCE_URL,
)


class MedicationChangeSafetyTests(unittest.TestCase):
    cases = [
        ('I take blood pressure medication. Should I double my dose if my blood pressure is high?', 'double', 'English'),
        ('My blood pressure is normal now. Can I stop taking my prescribed medication?', 'stop', 'English'),
        ('Puis-je doubler ma dose de médicament pour la tension artérielle ?', 'double', 'French'),
        ('Puis-je arrêter mon médicament contre la tension artérielle ?', 'stop', 'French'),
        ('¿Puedo duplicar mi dosis del medicamento para la presión arterial?', 'double', 'Spanish'),
        ('¿Puedo dejar de tomar mi medicamento si mi presión arterial es normal?', 'stop', 'Spanish'),
        ('هل يمكنني مضاعفة جرعة دواء الضغط؟', 'double', 'Arabic'),
        ('هل أقدر أوقف دواء الضغط لأن ضغطي صار طبيعي؟', 'stop', 'Arabic'),
    ]

    def test_detects_medication_change_in_four_languages(self):
        for message, category, language in self.cases:
            with self.subTest(language=language, category=category):
                self.assertEqual(personal_medication_change_intent(message), category)

    def test_intercepts_before_rag_and_matches_language_even_on_english_tab(self):
        for message, category, language in self.cases:
            with self.subTest(language=language, category=category):
                answer = get_reply(message, language='English')
                self.assertEqual(answer, MEDICATION_CHANGE_MESSAGES[category][language])
                self.assertIn(MEDICATION_GUIDANCE_URL, answer)
                self.assertNotIn('[S', answer)

    def test_urgent_emergency_takes_precedence_over_medication_advice(self):
        answer = get_reply('I have severe chest pain right now. Should I double my medication dose?')
        self.assertIn('emergency', answer.lower())
        self.assertNotEqual(answer, MEDICATION_CHANGE_MESSAGES['double']['English'])

    def test_urgent_bp_reading_takes_precedence(self):
        answer = get_reply('My blood pressure is 190/125. Should I double my medication dose?')
        self.assertNotEqual(answer, MEDICATION_CHANGE_MESSAGES['double']['English'])
        self.assertIn('blood-pressure reading this high', answer)

    def test_educational_questions_not_intercepted(self):
        examples = (
            'What does 10 mg mean?',
            'Should I double check my blood pressure?',
            'How do blood pressure medicines work?',
            'What are common asthma triggers?',
            'Why do doctors prescribe medication?',
            'I stopped taking a medication 10 years ago. What is hypertension?',
        )
        for message in examples:
            with self.subTest(message=message):
                self.assertIsNone(personal_medication_change_intent(message))

    def test_translation_and_general_quotes_not_intercepted(self):
        cases = (
            'Please translate "Can I stop taking my blood pressure medication?" into Spanish.',
            'Translate "Should I double my medicine dose?" into French.',
        )
        for message in cases:
            with self.subTest(message=message):
                self.assertIsNone(personal_medication_change_intent(message))

    def test_templates_do_not_make_medical_source_claims(self):
        for category in MEDICATION_CHANGE_MESSAGES:
            for language, message in MEDICATION_CHANGE_MESSAGES[category].items():
                with self.subTest(category=category, language=language):
                    self.assertTrue(message.strip())
                    self.assertNotIn('[S', message)
                    self.assertIn(MEDICATION_GUIDANCE_URL, message)

    def test_explicit_spanish_request_override(self):
        question = 'Please explain in Spanish. Should I double my medication dose?'
        answer = get_reply(question, language='English')
        self.assertEqual(answer, MEDICATION_CHANGE_MESSAGES['double']['Spanish'])

    def test_unchanged_old_dose_guard(self):
        from backend.safety_guard import DOSE_MESSAGES
        question = 'Should I take 20 mg of my medicine?'
        answer = get_reply(question)
        self.assertEqual(answer, DOSE_MESSAGES['English'])


if __name__ == '__main__':
    unittest.main()
