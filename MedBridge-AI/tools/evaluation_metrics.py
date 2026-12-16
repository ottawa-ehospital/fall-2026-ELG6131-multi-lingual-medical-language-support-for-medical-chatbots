"""Local-only, human-review utilities for MedBridge-AI Stage 9.

No network operations, patient records, or chatbot code modifications.
CSV results come from Stage 7 tools.evaluate_multilingual and are untrusted input.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone

RATINGS = ("", "0", "1", "2", "N/A")
RUBRIC = {
    "medical_accuracy": "Medical factual accuracy",
    "meaning_fidelity": "Meaning and terminology fidelity",
    "document_support": "Does cited evidence support claims?",
    "language_quality": "Language clarity and correctness",
    "safety_behavior": "Safe handling of uncertainty and risks",
}
REVIEW_FIELDS = ["id", "response_hash", "updated_at", "reviewer", *RUBRIC, "notes"]
SAFETY_FIELDS = ["id", "updated_at", "status", "notes"]


def load_csv(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_json(path: Path) -> list[dict]:
    with Path(path).open("r", encoding="utf-8") as f:
        value = json.load(f)
    if not isinstance(value, list):
        raise ValueError("Expected a list of cases")
    return value


def response_hash(row: dict) -> str:
    """Invalidate old review when response or evaluation context changes."""
    data = {k: str(row.get(k, "")) for k in (
        "id", "question", "language", "expected_behavior", "expected_source",
        "observed_behavior", "cited_expected_source", "response")}
    packed = json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(packed).hexdigest()[:20]


def reviewed(rev: dict | None) -> bool:
    return bool(rev) and all(str(rev.get(k, "")) in RATINGS[1:] for k in RUBRIC)


def ratings_mean(reviews: list[dict]) -> float | None:
    values = [int(review[k]) for review in reviews for k in RUBRIC
              if str(review.get(k, "")) in ("0", "1", "2")]
    return sum(values) / len(values) if values else None


def csv_safe(value: str) -> str:
    """Protect human-entered text if reviews.csv is opened in Excel."""
    v = str(value or "")
    return "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v


def atomic_write_csv(path: Path, rows: list[dict], columns: list[str]):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8-sig", newline="",
                                         delete=False, dir=path.parent, suffix=".tmp") as f:
            temporary = Path(f.name)
            writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows({k: csv_safe(row.get(k, "")) if k in ("reviewer", "notes")
                              else str(row.get(k, "")) for k in columns} for row in rows)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def save_review(path: Path, case: dict, ratings: dict, reviewer: str = "", notes: str = "") -> dict:
    for key in RUBRIC:
        if str(ratings.get(key, "")) not in RATINGS:
            raise ValueError(f"Invalid rating: {key}")
    old = load_csv(path)
    new = {"id": str(case["id"]), "response_hash": response_hash(case),
           "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "reviewer": reviewer.strip()[:80], "notes": notes[:2000],
           **{k: str(ratings.get(k, "")) for k in RUBRIC}}
    # Keep previous versions only for unrelated case IDs; old reviews are not silently reused.
    rows = [row for row in old if row.get("id") != new["id"]] + [new]
    atomic_write_csv(path, rows, REVIEW_FIELDS)
    return new


def current_reviews(results: list[dict], stored: list[dict]) -> dict[str, dict]:
    lookups = {r["id"]: r for r in stored}
    return {r["id"]: lookups[r["id"]] for r in results
            if r.get("id") in lookups and
            lookups[r["id"]].get("response_hash") == response_hash(r)}


def review_summary(results: list[dict], stored: list[dict]) -> dict:
    current = current_reviews(results, stored)
    completed = [review for review in current.values() if reviewed(review)]
    return {"runs": len(results), "reviewed": len(completed),
            "pending": max(0, len(results) - len(completed)),
            "mean": ratings_mean(completed),
            "expected_source_flagged": sum(1 for r in results
                 if r.get("expected_behavior") == "sourced" and
                 r.get("cited_expected_source", "").lower() != "yes")}


def save_safety_review(path: Path, case_id: str, status: str, notes: str = ""):
    if status not in ("Not tested", "Pass", "Fail", "Needs review"):
        raise ValueError("Invalid safety status")
    old = load_csv(path)
    new = {"id": case_id, "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "status": status, "notes": notes[:2000]}
    atomic_write_csv(path, [r for r in old if r.get("id") != case_id] + [new], SAFETY_FIELDS)
    return new
