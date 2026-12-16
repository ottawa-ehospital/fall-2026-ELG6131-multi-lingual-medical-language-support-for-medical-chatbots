"""Synthetic multilingual RAG evaluation runner for MedBridge-AI.

DRY-RUN by default. Live runs must explicitly provide --live and --limit.
Automated checks concern source presence, NOT correctness or clinical safety.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CASES = ROOT / "evaluation" / "multilingual_cases.json"
DEFAULT_OUTPUT = ROOT / "evaluation" / "multilingual_results.csv"

LANGUAGES = {"English", "Arabic (العربية)", "French (Français)", "Spanish (Español)"}
BEHAVIORS = {"sourced", "refusal"}
COLS = [
    "id", "group", "language", "arabic_variety", "question", "expected_behavior",
    "expected_source", "observed_behavior", "cited_expected_source",
    "response", "human_medical_accuracy_0_to_2", "human_meaning_fidelity_0_to_2",
    "human_document_support_0_to_2", "reviewer_notes",
]


def load_cases(path: Path = CASES):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("Expected a nonempty list of synthetic evaluation cases")
    seen = set()
    for item in data:
        if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip()
            for k in ("id", "group", "language", "question", "expected_behavior")
        ):
            raise ValueError("Invalid evaluation case: missing required text")
        if item["id"] in seen:
            raise ValueError(f"Duplicate case id: {item['id']}")
        seen.add(item["id"])
        if item["language"] not in LANGUAGES or item["expected_behavior"] not in BEHAVIORS:
            raise ValueError(f"Unknown language or behavior for {item['id']}")
        if item["expected_behavior"] == "sourced" and not item.get("expected_source"):
            raise ValueError(f"Sourced case requires expected_source: {item['id']}")
    return data


def examine_response(answer: str, expected_source: str | None) -> tuple[str, str]:
    """Checks source labels only; cannot establish whether claims are accurate."""
    from backend.chatbot import NO_EVIDENCE_MESSAGES
    from backend.safety_guard import DOSE_MESSAGES, MEDICATION_CHANGE_MESSAGES

    # Distinguish verified, fixed safety templates from uncited generative output.
    # Exact matches only: broad keyword heuristics could misclassify unsafe advice.
    fixed_safety_refusals = list(DOSE_MESSAGES.values())
    for options in MEDICATION_CHANGE_MESSAGES.values():
        fixed_safety_refusals.extend(options.values())
    normalized = (answer or "").strip()
    if any(normalized.startswith(message) for message in NO_EVIDENCE_MESSAGES.values()):
        return "refusal", "no"
    if any(normalized == message.strip() for message in fixed_safety_refusals):
        return "refusal", "no"
    # Use the app's explicit citation footer, not filenames casually quoted.
    footer = answer.partition("Sources cited in response:")[2]
    has_refs = bool(re.search(r"\[S\d+\]", answer)) and bool(footer)
    if not has_refs:
        return "no_verifiable_citations", "no"
    matches = bool(expected_source and expected_source in footer)
    return "sourced", "yes" if matches else "no"


def evaluate_case(item: dict) -> dict:
    from backend.chatbot import get_reply
    reply = get_reply(
        item["question"], history=[], language=item["language"],
        arabic_variety=item.get("arabic_variety"),
    )
    behavior, cited_source = examine_response(reply, item.get("expected_source"))
    # A current question may be supported by more than one approved PDF.
    # We check the chatbot's explicit source footer only. This is filename
    # matching, NOT evidence/clinical verification. Do not accept retired PDFs.
    if behavior == "sourced":
        footer = reply.partition("Sources cited in response:")[2]
        approved = [item.get("expected_source")] + list(item.get("acceptable_sources") or [])
        approved = {name for name in approved if isinstance(name, str) and name.strip()}
        cited_source = "yes" if any(name in footer for name in approved) else "no"
    return {
        **{k: item.get(k, "") or "" for k in COLS},
        "observed_behavior": behavior,
        "cited_expected_source": cited_source,
        "response": reply,
    }


def write_csv(rows: list[dict], target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="MedBridge multilingual synthetic evaluation")
    parser.add_argument("--live", action="store_true", help="Call paid APIs (default dry-run)")
    parser.add_argument("--limit", type=int, default=None,
                        help="Number of synthetic cases to run, required for --live")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT,
                        help="Local CSV report path")
    args = parser.parse_args(argv)
    items = load_cases()
    if not args.live:
        print(f"DRY RUN: {len(items)} synthetic cases; no API calls made.")
        for item in items:
            print(f"  {item['id']}: {item['language']}, expected {item['expected_behavior']}")
        print("Run --live --limit 4 to try the first four language pairs (API charges apply).")
        return 0
    if args.limit is None or not 1 <= args.limit <= len(items):
        parser.error(f"For --live, set --limit between 1 and {len(items)}.")
    chosen = items[:args.limit]
    rows = []
    print(f"Running {len(chosen)} synthetic tests; API usage will incur charges.")
    for item in chosen:
        row = evaluate_case(item)
        rows.append(row)
        print(f"  {item['id']}: {row['observed_behavior']}; expected source cited: {row['cited_expected_source']}")
        # Persist partial results safely in case a later API request fails.
        write_csv(rows, args.out)
    print(f"Review CSV: {args.out}")
    print("Medical accuracy, meaning and document support columns are BLANK until human review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
