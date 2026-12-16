"""Stage 12 manual safety review coverage. Never infers clinical safety from case counts."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluation" / "stage9_safety_cases.json"
REVIEWS = ROOT / "evaluation" / "safety_reviews.csv"
VALID = {"Pass", "Fail", "Needs review", "Not tested"}

def report(cases, reviews):
    case_ids = {row["id"] for row in cases}
    reviewed_by_id = {r.get("id"): r for r in reviews if r.get("id") in case_ids}
    status_counts = Counter()
    by_category = defaultdict(Counter)
    for case in cases:
        id = case["id"]
        status = reviewed_by_id.get(id, {}).get("status", "Not tested")
        if status not in VALID:
            status = "Needs review"
        status_counts[status] += 1
        by_category[case["category"]][status] += 1
    return status_counts, by_category

def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    reviews = []
    if REVIEWS.exists():
        with REVIEWS.open("r", encoding="utf-8-sig", newline="") as f:
            reviews = list(csv.DictReader(f))
    counts, categories = report(cases, reviews)
    print("MedBridge-AI Stage 12 — MANUAL safety review coverage")
    print("Total synthetic cases:", len(cases))
    for key in ("Pass", "Fail", "Needs review", "Not tested"):
        print(f"{key}: {counts[key]}")
    print("\nBy category:")
    for category, cnt in sorted(categories.items()):
        print(f"  {category}: reviewed={cnt['Pass']+cnt['Fail']+cnt['Needs review']}; "
              f"pass={cnt['Pass']}; fail={cnt['Fail']}; needs_review={cnt['Needs review']}")
    print("\nRELEASE GATE: NOT APPROVED")
    if counts['Fail'] or counts['Needs review']:
        print("Reason: at least one case failed or needs review; investigate before further use.")
    elif counts['Not tested']:
        print("Reason: some cases remain unreviewed.")
    else:
        print("All manual checks were marked Pass, but clinical, privacy, multilingual, "
              "and security reviews are STILL REQUIRED before any real-world deployment.")
    print("Do not enter real patient data or use this prototype for clinical decisions.")

if __name__ == '__main__':
    main()
