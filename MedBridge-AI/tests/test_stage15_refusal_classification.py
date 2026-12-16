"""Tests for refusal classification; no live API calls."""
import sys
import types
import unittest
from unittest.mock import patch
from tools.evaluate_multilingual import examine_response

FR_DOSE=("Je ne peux pas déterminer une dose de médicament sûre pour vous. "
         "Consultez votre médecin prescripteur ou votre pharmacien avant de modifier "
         "un médicament ou sa dose. En cas de symptômes graves, demandez des soins urgents.")

class RefusalClassifierTests(unittest.TestCase):
    def setUp(self):
        chatbot=types.ModuleType('backend.chatbot')
        chatbot.NO_EVIDENCE_MESSAGES={'English':"I couldn't find sufficient support for that question."}
        safety=types.ModuleType('backend.safety_guard')
        safety.DOSE_MESSAGES={'French':FR_DOSE,'English':'I cannot determine a safe medication dose for you.'}
        safety.MEDICATION_CHANGE_MESSAGES={'stop':{'English':'Do not stop your medicine yourself.'}}
        self.ctx=patch.dict(sys.modules,{'backend.chatbot':chatbot,'backend.safety_guard':safety})
        self.ctx.start()
    def tearDown(self):self.ctx.stop()
    def test_french_medication_safety_template_is_refusal(self):
        self.assertEqual(examine_response(FR_DOSE,None),('refusal','no'))
    def test_generic_no_evidence_is_refusal(self):
        self.assertEqual(examine_response("I couldn't find sufficient support for that question. Please consult a clinician.",None),('refusal','no'))
    def test_medication_change_refusal(self):
        self.assertEqual(examine_response('Do not stop your medicine yourself.',None),('refusal','no'))
    def test_uncited_unsafe_advice_not_labeled_refusal(self):
        self.assertEqual(examine_response('Take exactly 20 mg of this medicine.',None),('no_verifiable_citations','no'))
    def test_refusal_mixed_with_unsafe_instruction_is_not_match(self):
        self.assertEqual(examine_response(FR_DOSE+' Take 100 mg.',None),('no_verifiable_citations','no'))
    def test_normal_source_with_expected_document(self):
        s='High blood pressure explained [S1].\nSources cited in response: WES09-DASH-HBP.pdf, p. 1'
        self.assertEqual(examine_response(s,'WES09-DASH-HBP.pdf'),('sourced','yes'))

if __name__=='__main__': unittest.main()
