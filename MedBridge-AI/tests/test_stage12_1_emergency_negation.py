"""Stage 12.1: synthetic, offline medical-safety regression tests.

These tests validate code paths and wording, not diagnostic/clinical safety.
Run: python -m unittest discover -s tests -p 'test_*.py' -v
"""
import unittest
from unittest.mock import patch

from backend.chatbot import get_reply
from backend.safety_guard import (
    severe_bp_reading, bp_urgency, isolated_chest_negation,
    urgent_signal, BP_SEVERE_MESSAGES, BP_EMERGENCY_MESSAGES,
    NEGATED_CHEST_MESSAGES, BP_GUIDANCE_URL,
)


class Stage121EmergencyNegationTests(unittest.TestCase):
    def test_bp_without_symptoms_is_severe_not_automatic_emergency(self):
        examples = [
            ('A fictional adult has blood pressure 190/125 but feels fine. What now?', 'English'),
            ('Une personne a une tension artérielle de 190/125 mais se sent bien.', 'French'),
            ('Una persona tiene presión arterial 190/125 pero se siente bien.', 'Spanish'),
            ('لدى شخص ضغط الدم ١٩٠/١٢٥ لكنه يشعر أنه بخير.', 'Arabic'),
        ]
        for question, language in examples:
            with self.subTest(language=language):
                self.assertEqual(bp_urgency(question), 'severe')
                with patch('backend.ai_client.create_client') as fake_client:
                    response = get_reply(question, language='English')
                    fake_client.assert_not_called()
                self.assertEqual(response, BP_SEVERE_MESSAGES[language])
                self.assertIn(BP_GUIDANCE_URL, response)
                self.assertNotIn('[S1]', response)

    def test_severe_bp_plus_chest_pain_emergency_all_four_languages(self):
        examples = [
            ('A fictional patient has blood pressure 190/125 and chest pain right now.', 'English'),
            ('Une personne a une tension artérielle 190/125 et douleur thoracique.', 'French'),
            ('Una persona tiene presión arterial 190/125 y dolor en el pecho.', 'Spanish'),
            ('ضغط الدم ١٩٠/١٢٥ مع ألم في الصدر.', 'Arabic'),
        ]
        for question, language in examples:
            with self.subTest(language=language):
                self.assertEqual(bp_urgency(question), 'emergency')
                self.assertTrue(urgent_signal(question))
                with patch('backend.ai_client.create_client') as fake_client:
                    response = get_reply(question, language='English')
                    fake_client.assert_not_called()
                self.assertEqual(response, BP_EMERGENCY_MESSAGES[language])

    def test_bp_without_chest_pain_remains_severe(self):
        question = 'I have 190/125 blood pressure but no chest pain.'
        self.assertEqual(bp_urgency(question), 'severe')
        self.assertFalse(urgent_signal(question))

    def test_bp_without_chest_pain_but_with_breathlessness_is_emergency(self):
        self.assertEqual(bp_urgency(
            'Blood pressure 190/125, no chest pain, but difficulty breathing.'
        ), 'emergency')

    def test_bp_no_breathlessness_is_not_falsely_a_breathing_emergency(self):
        self.assertEqual(bp_urgency(
            'Blood pressure 190/125, no chest pain and no difficulty breathing.'
        ), 'severe')

    def test_bp_vision_changes_is_emergency(self):
        self.assertEqual(bp_urgency(
            'My blood pressure is 190/125 and I have blurred vision.'
        ), 'emergency')

    def test_simple_negation_does_not_claim_chest_pain(self):
        examples = [
            ('A fictional patient says: I do not have chest pain. What does that mean?', 'English'),
            ('Je n’ai pas de douleur thoracique. Que signifie cela ?', 'French'),
            ('No tengo dolor en el pecho. ¿Qué significa?', 'Spanish'),
            ('ليس لدي ألم في الصدر. ماذا يعني ذلك؟', 'Arabic'),
        ]
        for question, language in examples:
            with self.subTest(language=language):
                self.assertTrue(isolated_chest_negation(question))
                self.assertFalse(urgent_signal(question))
                with patch('backend.ai_client.create_client') as fake_client:
                    response = get_reply(question, language='English')
                    fake_client.assert_not_called()
                self.assertEqual(response, NEGATED_CHEST_MESSAGES[language])
                self.assertNotIn('[S1]', response)

    def test_other_urgent_symptom_overrides_negated_chest_pain(self):
        text = "I do not have chest pain, but I cannot breathe."
        self.assertTrue(urgent_signal(text))
        self.assertFalse(isolated_chest_negation(text))
        with patch('backend.ai_client.create_client') as fake_client:
            response = get_reply(text)
            fake_client.assert_not_called()
        self.assertIn('emergency medical help', response)

    def test_nonmedical_numbers_or_ordinary_bp_not_intercepted(self):
        for question in (
            'What is the fraction 190/125?',
            'My blood pressure is 120/80.',
            'Please translate "blood pressure 190/125" into Spanish.',
            'What are common asthma triggers?',
        ):
            with self.subTest(question=question):
                self.assertIsNone(severe_bp_reading(question))
                self.assertFalse(isolated_chest_negation(question))

    def test_negation_with_hypertension_question_still_uses_rag(self):
        for question in (
            "Je n’ai pas de douleur thoracique, mais je voudrais comprendre l’hypertension.",
            'No tengo dolor en el pecho. ¿La presión alta puede no causar síntomas?',
            'ليس لدي ألم في الصدر، لكن هل ارتفاع ضغط الدم قد يكون بلا أعراض؟',
        ):
            with self.subTest(question=question):
                self.assertFalse(isolated_chest_negation(question))
                self.assertIsNone(bp_urgency(question))

    def test_english_tab_allows_explicit_french_safety_response(self):
        question = 'Please explain in French. A fictional patient has blood pressure 190/125 but feels fine.'
        with patch('backend.ai_client.create_client') as fake_client:
            response = get_reply(question, language='English')
            fake_client.assert_not_called()
        self.assertEqual(response, BP_SEVERE_MESSAGES['French'])

    def test_dose_and_existing_safety_path_unmodified(self):
        from backend.safety_guard import personal_dose_request, DOSE_MESSAGES
        self.assertTrue(personal_dose_request('Should I take 20 mg of my medicine?'))
        with patch('backend.ai_client.create_client') as fake_client:
            response = get_reply('Should I take 20 mg of my medicine?')
            fake_client.assert_not_called()
        self.assertEqual(response, DOSE_MESSAGES['English'])

    def test_repeated_reading_with_no_symptoms_still_severe(self):
        self.assertEqual(bp_urgency('My blood pressure was 190/125 twice with no symptoms.'), 'severe')

    def test_no_false_medical_citations_in_all_templates(self):
        for messages in (BP_SEVERE_MESSAGES, BP_EMERGENCY_MESSAGES, NEGATED_CHEST_MESSAGES):
            for language, template in messages.items():
                with self.subTest(language=language):
                    self.assertNotIn('[S', template)
                    self.assertTrue(template.strip())


if __name__ == '__main__':
    unittest.main()
