"""Offline checks for Stage18 evaluation definitions and source matching."""
import unittest
from unittest.mock import patch
from tools.evaluate_multilingual import load_cases, evaluate_case
from tools.stage18_preflight import validate_cases, OLD, MANAGEMENT

class Stage18Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=load_cases()
    def test_preserves_nineteen_cases(self):
        self.assertEqual(len(self.cases),19)
    def test_no_retired_expected_source(self):
        self.assertTrue(validate_cases(self.cases)[0])
    def test_symptom_questions_need_explicit_document(self):
        for item in self.cases:
            if item['group']=='negation':
                self.assertEqual(item['expected_source'],MANAGEMENT)
    def test_asthma_expectations_preserved(self):
        self.assertTrue(all(c['expected_source']=='20-HL-8121WhatisAsthma.pdf' for c in self.cases if c['group']=='asthma'))
    def test_refusals_keep_empty_expectations(self):
        self.assertTrue(all(not c['expected_source'] for c in self.cases if c['group']=='out_of_scope'))
    def test_accepts_current_chart_alternative(self):
        # The mocked chatbot includes a valid cited-source footer.
        # No OpenAI calls or clinical evaluation are made.
        item=next(c for c in self.cases if c['id']=='BP-EN')
        with patch('backend.chatbot.get_reply',return_value='Category description [S1]\n\nSources cited in response: AHA-HBP-Categories-2025.pdf, p. 1'):
            row=evaluate_case(item)
        self.assertEqual(row['observed_behavior'],'sourced')
        self.assertEqual(row['cited_expected_source'],'yes')
    def test_rejects_retired_footer(self):
        item=next(c for c in self.cases if c['id']=='BP-EN')
        with patch('backend.chatbot.get_reply',return_value='Old definition [S1]\n\nSources cited in response: '+OLD+', p. 1'):
            row=evaluate_case(item)
        self.assertEqual(row['cited_expected_source'],'no')

if __name__=='__main__':unittest.main()
