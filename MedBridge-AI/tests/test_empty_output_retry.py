"""Offline tests for empty-output handling. No API key or network required."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.chatbot import _answer_response


def fake_response(text, status="completed", reason=None):
    return SimpleNamespace(
        output_text=text,
        status=status,
        incomplete_details=(SimpleNamespace(reason=reason) if reason else None),
        usage=SimpleNamespace(
            output_tokens=10,
            output_tokens_details=SimpleNamespace(reasoning_tokens=4),
        ),
    )


class EmptyOutputTests(unittest.TestCase):
    def make_client(self, responses):
        calls = []
        iterator = iter(responses)
        def create(**kwargs):
            calls.append(kwargs)
            return next(iterator)
        return SimpleNamespace(responses=SimpleNamespace(create=create)), calls

    def test_ordinary_answer_does_not_retry(self):
        client, calls = self.make_client([fake_response("BP information [S1]")])
        self.assertEqual(_answer_response(client, "gpt-5-mini", "instructions", []), "BP information [S1]")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["max_output_tokens"], 2800)
        self.assertEqual(calls[0]["reasoning"], {"effort": "low"})
        self.assertEqual(calls[0]["store"], False)

    def test_incomplete_output_limit_retries_once(self):
        client, calls = self.make_client([
            fake_response("", status="incomplete", reason="max_output_tokens"),
            fake_response("Supported answer [S1]"),
        ])
        with self.assertLogs('backend.chatbot', level='WARNING') as logs:
            answer = _answer_response(client, "gpt-5-mini", "instructions", [])
        self.assertEqual(answer, "Supported answer [S1]")
        self.assertEqual([c['max_output_tokens'] for c in calls], [2800, 5200])
        self.assertNotIn('instructions', logs.output[0])

    def test_never_retry_completed_empty_or_refusal(self):
        client, calls = self.make_client([fake_response("")])
        with self.assertLogs('backend.chatbot', level='WARNING'):
            answer = _answer_response(client, "gpt-5-mini", "instructions", [])
        self.assertEqual(answer, "")
        self.assertEqual(len(calls), 1)

    def test_retry_is_bounded(self):
        client, calls = self.make_client([
            fake_response("", status="incomplete", reason="max_output_tokens"),
            fake_response("", status="incomplete", reason="max_output_tokens"),
        ])
        with self.assertLogs('backend.chatbot', level='WARNING'):
            answer = _answer_response(client, "gpt-5-mini", "instructions", [])
        self.assertEqual(answer, "")
        self.assertEqual(len(calls), 2)

    def test_other_incomplete_reason_does_not_retry(self):
        client, calls = self.make_client([fake_response("", status="incomplete", reason="content_filter")])
        with self.assertLogs('backend.chatbot', level='WARNING'):
            answer = _answer_response(client, "gpt-5-mini", "instructions", [])
        self.assertEqual(answer, "")
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
