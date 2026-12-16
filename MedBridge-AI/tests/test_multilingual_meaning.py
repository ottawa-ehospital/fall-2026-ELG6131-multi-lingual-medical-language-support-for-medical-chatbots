"""Stage 7 offline checks: no medical claims, network, or API needed."""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.meaning_safety import extract_anchors, build_meaning_reminder
from backend.chatbot import build_instructions, get_reply
from tools.evaluate_multilingual import load_cases, examine_response, main


class MeaningSafetyTests(unittest.TestCase):
    def test_english_numbers_negation_units(self):
        anchors = extract_anchors("I do not have a headache. I read 5 mg, not 50 mg.")
        self.assertEqual(anchors.numbers, ("5", "50"))
        self.assertEqual(anchors.units, ("mg",))
        self.assertEqual(anchors.negations, ("not",))

    def test_french_uncertainty_negation(self):
        result = extract_anchors("Peut-être que je n'ai pas de symptômes depuis 3 jours.")
        self.assertIn("Peut-être", result.uncertainties)
        self.assertIn("pas", result.negations)
        self.assertIn("3", result.numbers)

    def test_spanish_negation_units_and_decimal(self):
        result = extract_anchors("No tengo dolor; la etiqueta dice 2,5 mg.")
        self.assertIn("No", result.negations)
        self.assertIn("2,5", result.numbers)
        self.assertIn("mg", result.units)

    def test_arabic_negation_arabic_indic_numbers(self):
        result = extract_anchors("مش عندي صداع، ربما الجرعة ٥ ملغ.")
        self.assertIn("مش", result.negations)
        self.assertIn("ربما", result.uncertainties)
        self.assertIn("٥", result.numbers)
        self.assertIn("ملغ", result.units)

    def test_gulf_variant(self):
        result = extract_anchors("ما في ألم، يمكن الضغط مرتفع؟")
        self.assertIn("ما", result.negations)
        self.assertIn("يمكن", result.uncertainties)

    def test_safe_reminder_preserves_original_spelling(self):
        reminder = build_meaning_reminder("No tengo síntomas, quizá 5,5 mg?")
        self.assertIn("5,5", reminder)
        self.assertIn("quizá", reminder)
        self.assertIn("No", reminder)
        self.assertIn("UNTRUSTED DATA", reminder)

    def test_no_anchors_no_addendum(self):
        self.assertEqual(build_meaning_reminder("What is hypertension?"), "")

    def test_no_change_to_legacy_prompt_calls(self):
        old = build_instructions("English", None, [])
        with_anchors = build_instructions("English", None, [], user_message="I do not have 5 mg")
        self.assertIn("NO MEDICAL DOCUMENTS", old)
        self.assertIn("NO MEDICAL DOCUMENTS", with_anchors)
        self.assertIn("5", with_anchors)
        self.assertNotIn("MEANING-PRESERVATION REMINDER", old)

    def test_selected_dialect_retained(self):
        prompt = build_instructions("Arabic (العربية)", "Egyptian Arabic (المصرية)", [], user_message="مش فاهم")
        self.assertIn("Egyptian Arabic", prompt)
        self.assertIn("مش", prompt)

    @patch("backend.chatbot._answer_response", return_value="No symptoms described. [S1]")
    @patch("backend.chatbot.classify_evidence", return_value="SUPPORTED")
    @patch("rag_service.engine.retrieve", return_value=[
        {"id":"S1", "source":"synthetic.pdf", "page":1, "text":"A synthetic passage."}
    ])
    @patch("backend.ai_client.create_client")
    def test_get_reply_passes_original_negation_into_instructions(self, client, retrieve, gate, answer):
        client.return_value = SimpleNamespace()
        result = get_reply("I do not have a headache. What is 5 mg?", language="English")
        self.assertIn("synthetic.pdf", result)
        prompt = answer.call_args.args[2]
        self.assertIn("not", prompt)
        self.assertIn("5", prompt)
        self.assertIn("MEANING-PRESERVATION REMINDER", prompt)

    def test_all_evaluation_cases_are_valid(self):
        cases = load_cases()
        self.assertGreaterEqual(len(cases), 16)
        self.assertEqual(len({c['id'] for c in cases}), len(cases))
        self.assertEqual({c['language'] for c in cases},
                         {"English", "Arabic (العربية)", "French (Français)", "Spanish (Español)"})

    def test_auto_citation_check_is_limited(self):
        self.assertEqual(examine_response("Text [S1]\n\nSources cited in response: bp.pdf, p. 1", "bp.pdf"), ("sourced", "yes"))
        self.assertEqual(examine_response("No source [S1]", "bp.pdf"), ("no_verifiable_citations", "no"))
        self.assertEqual(examine_response("Text [S99]\n\nSources cited in response: bp.pdf, p. 1", "other.pdf"), ("sourced", "no"))

    def test_dry_run_makes_no_api_calls(self):
        with patch("tools.evaluate_multilingual.evaluate_case", side_effect=AssertionError("API called")):
            self.assertEqual(main([]), 0)

    def test_live_requires_limit(self):
        with self.assertRaises(SystemExit):
            main(["--live"])


if __name__ == "__main__":
    unittest.main()
