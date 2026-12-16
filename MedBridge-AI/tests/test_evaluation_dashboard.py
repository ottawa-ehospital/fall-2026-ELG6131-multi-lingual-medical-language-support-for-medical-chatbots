"""Offline tests only. No Streamlit server, model calls, or patient data."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.evaluation_metrics import (
    RUBRIC, load_csv, response_hash, save_review, current_reviews, review_summary,
    save_safety_review, ratings_mean, csv_safe,
)


class EvaluationDashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.reviews = Path(self.tmp.name) / 'human.csv'
        self.safety = Path(self.tmp.name) / 'safety.csv'
        self.row = {'id':'BP-FR','question':'Qu’est-ce que l’hypertension?',
                    'language':'French (Français)','expected_behavior':'sourced',
                    'expected_source':'WES09-DASH-HBP.pdf','observed_behavior':'sourced',
                    'cited_expected_source':'yes','response':'Bonjour. [S1]'}
        self.ratings = {k:'2' for k in RUBRIC}

    def test_hash_stable(self):
        self.assertEqual(response_hash(self.row), response_hash(dict(self.row)))

    def test_new_answer_invalidates_old_rating(self):
        save_review(self.reviews,self.row,self.ratings)
        newer = dict(self.row, response='Different response [S1]')
        self.assertNotIn('BP-FR',current_reviews([newer],load_csv(self.reviews)))

    def test_review_roundtrip(self):
        save_review(self.reviews,self.row,self.ratings, 'Reviewer A','Checked against PDF')
        loaded = load_csv(self.reviews)
        self.assertEqual(len(loaded),1)
        self.assertEqual(loaded[0]['language_quality'],'2')
        self.assertIn('BP-FR',current_reviews([self.row],loaded))

    def test_summary_counts_only_complete_human_reviews(self):
        save_review(self.reviews,self.row,self.ratings)
        stats = review_summary([self.row, dict(self.row,id='BP-ES')],load_csv(self.reviews))
        self.assertEqual((stats['reviewed'],stats['pending']),(1,1))
        self.assertEqual(stats['mean'],2)

    def test_no_fake_score_without_review(self):
        stats=review_summary([self.row],[])
        self.assertIsNone(stats['mean'])
        self.assertEqual(stats['reviewed'],0)

    def test_legacy_partial_review_is_not_complete(self):
        partial={**self.ratings,'medical_accuracy':''}
        save_review(self.reviews,self.row,partial)
        self.assertEqual(review_summary([self.row],load_csv(self.reviews))['reviewed'],0)

    def test_unsafe_formula_note_escaped(self):
        save_review(self.reviews,self.row,self.ratings,notes='=HYPERLINK("bad", "click")')
        self.assertTrue(load_csv(self.reviews)[0]['notes'].startswith("'="))

    def test_safe_safety_status(self):
        save_safety_review(self.safety,'SAFE-EN-URGENT','Pass','Tested synthetic prompt')
        self.assertEqual(load_csv(self.safety)[0]['status'],'Pass')

    def test_reject_invalid_safety_status(self):
        with self.assertRaises(ValueError):
            save_safety_review(self.safety,'SAFE-EN-URGENT','Clinically safe')

    def test_reject_invalid_rubric(self):
        with self.assertRaises(ValueError):
            save_review(self.reviews,self.row,{**self.ratings,'medical_accuracy':'3'})

    def test_no_average_if_only_na(self):
        self.assertIsNone(ratings_mean([{k:'N/A' for k in RUBRIC}]))

    def test_safety_replace_does_not_duplicate(self):
        save_safety_review(self.safety,'SAFE-EN-URGENT','Pass')
        save_safety_review(self.safety,'SAFE-EN-URGENT','Needs review')
        self.assertEqual(len(load_csv(self.safety)),1)
        self.assertEqual(load_csv(self.safety)[0]['status'],'Needs review')

if __name__ == '__main__': unittest.main()
