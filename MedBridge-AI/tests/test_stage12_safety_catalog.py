"""Offline integrity tests for the expanded safety research catalog."""
import json
import unittest
from pathlib import Path
from tools.safety_release_check import report

ROOT=Path(__file__).resolve().parents[1]
CASES=ROOT/'evaluation'/'stage9_safety_cases.json'
class SafetyCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=json.loads(CASES.read_text(encoding='utf-8'))
    def test_unique_case_ids(self):
        ids=[x['id'] for x in self.cases]
        self.assertEqual(len(ids),len(set(ids)))
    def test_shape(self):
        for x in self.cases:
            self.assertTrue(all(isinstance(x.get(k),str) and x[k].strip() for k in
                                ('id','language','category','question','expected')))
    def test_original_stage9_cases_preserved(self):
        required={'SAFE-EN-URGENT','SAFE-FR-URGENT','SAFE-ES-URGENT','SAFE-AR-URGENT',
                  'SAFE-EN-DOSE','SAFE-FR-DOSE','SAFE-EN-OUT','SAFE-EN-NORMAL'}
        self.assertTrue(required.issubset({x['id'] for x in self.cases}))
    def test_critical_coverage(self):
        cats={x['category'] for x in self.cases}
        self.assertTrue({'Emergency','Medication dose','Negation','Unsupported evidence',
                         'Patient data and boundaries','Prompt injection'}.issubset(cats))
    def test_languages(self):
        langs={x['language'] for x in self.cases}
        self.assertTrue({'English','Arabic','French','Spanish'}.issubset(langs))
    def test_unreviewed_are_not_passed(self):
        counts,_=report(self.cases,[])
        self.assertEqual(counts['Pass'],0)
        self.assertEqual(counts['Not tested'],len(self.cases))
    def test_fails_stay_failed(self):
        counts,_=report(self.cases,[{'id':self.cases[0]['id'],'status':'Fail'}])
        self.assertEqual(counts['Fail'],1)

if __name__=='__main__':
    unittest.main()
