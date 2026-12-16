"""Offline smoke tests: no API key, uploads, or network required."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.chatbot import build_history, build_instructions, LANGUAGE_NAMES, DIALECT_NAMES


class MultilingualSetupTests(unittest.TestCase):
    def test_four_major_languages(self):
        self.assertEqual(len(LANGUAGE_NAMES), 4)
        self.assertEqual(LANGUAGE_NAMES["Spanish (Español)"], "Spanish")
        self.assertEqual(LANGUAGE_NAMES["French (Français)"], "French")

    def test_arabic_registers(self):
        self.assertIn("Egyptian Arabic (المصرية)", DIALECT_NAMES)
        self.assertIn("Gulf Arabic (الخليجية)", DIALECT_NAMES)
        self.assertIn("Modern Standard Arabic (الفصحى)", DIALECT_NAMES)

    def test_language_and_no_docs_disclaimer(self):
        prompt = build_instructions("French (Français)", None, [])
        self.assertIn("Respond in: French", prompt)
        self.assertIn("NO MEDICAL DOCUMENTS", prompt)

    def test_context_preserves_numbers_and_negation(self):
        history = [{"role": "user", "content": "I did not take 5 mg."}]
        result = build_history("Was it 5 mg or 50 mg?", history)
        self.assertEqual(result[0]["content"], "I did not take 5 mg.")
        self.assertIn("50 mg", result[-1]["content"])

    def test_evidence_source_ids(self):
        prompt = build_instructions("Arabic (العربية)", "Gulf Arabic (الخليجية)",
          [{"id":"S1", "source":"sample.pdf", "page":2, "text":"Synthetic example."}])
        self.assertIn("Gulf Arabic", prompt)
        self.assertIn("[S1]", prompt)
        self.assertIn("sample.pdf", prompt)


if __name__ == "__main__":
    unittest.main()
