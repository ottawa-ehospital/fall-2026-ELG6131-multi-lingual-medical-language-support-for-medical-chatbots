"""Stage 7.1: UI language is the default, but user language/request wins."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from backend.language_policy import resolve_response_language
from backend.chatbot import get_reply, build_instructions, NO_EVIDENCE_MESSAGES

class LanguageOverrideTests(unittest.TestCase):
    def test_explicit_request_overrides_english_tab(self):
        self.assertEqual(resolve_response_language('English', 'Please explain this in French.'), 'French')
        self.assertEqual(resolve_response_language('English', 'Please answer in Spanish.'), 'Spanish')
        self.assertEqual(resolve_response_language('English', 'Can you respond in Arabic?'), 'Arabic')

    def test_actual_message_language_overrides_selector(self):
        self.assertEqual(resolve_response_language('English', "Qu'est-ce que l'hypertension artérielle ?"), 'French')
        self.assertEqual(resolve_response_language('English', '¿Qué es la presión arterial alta?'), 'Spanish')
        self.assertEqual(resolve_response_language('English', 'ما هو ارتفاع ضغط الدم؟'), 'Arabic')
        self.assertEqual(resolve_response_language('French (Français)', 'What is high blood pressure?'), 'English')

    def test_explicit_wins_over_current_language(self):
        self.assertEqual(resolve_response_language('English', 'Por favor, explain in French.'), 'French')
        self.assertEqual(resolve_response_language('English', 'بالإنجليزية اشرح'), 'English')

    def test_ambiguous_uses_ui_default(self):
        self.assertEqual(resolve_response_language('Spanish (Español)', 'OK'), 'Spanish')
        self.assertEqual(resolve_response_language('French (Français)', '5 mg'), 'French')

    def test_prompt_selected_language_is_default_only(self):
        prompt = build_instructions('English', None, [], user_message='Please explain it in Spanish.')
        self.assertIn('Respond in: Spanish.', prompt)
        self.assertIn('only the default response language', prompt)

    @patch('backend.chatbot._answer_response',return_value='An example response. [S1]')
    @patch('backend.chatbot.classify_evidence',return_value='SUPPORTED')
    @patch('rag_service.engine.retrieve',return_value=[{'id':'S1','text':'Synthetic source','source':'synthetic.pdf','page':1}])
    @patch('backend.ai_client.create_client',return_value=SimpleNamespace())
    def test_sourced_answer_language_override(self,*_args):
        answer=get_reply('Please explain hypertension in French.',language='English')
        self.assertIn('synthetic.pdf',answer)

    @patch('backend.chatbot.classify_evidence',return_value='UNSUPPORTED')
    @patch('rag_service.engine.retrieve',return_value=[])
    @patch('backend.ai_client.create_client',return_value=SimpleNamespace())
    def test_rejected_answers_also_use_message_language(self,*_args):
        answer=get_reply('¿Qué es la hipertensión?',language='English')
        self.assertEqual(answer,NO_EVIDENCE_MESSAGES['Spanish'])
        answer=get_reply("Qu'est-ce que l'hypertension artérielle ?", language='English')
        self.assertEqual(answer,NO_EVIDENCE_MESSAGES['French'])
        answer=get_reply('What is blood pressure?', language='French (Français)')
        self.assertEqual(answer,NO_EVIDENCE_MESSAGES['English'])

    def test_previous_language_dialect_retained(self):
        prompt=build_instructions('Arabic (العربية)','Gulf Arabic (الخليجية)',[],user_message='وش يعني ارتفاع الضغط؟')
        self.assertIn('Gulf Arabic',prompt)

if __name__=='__main__': unittest.main()
