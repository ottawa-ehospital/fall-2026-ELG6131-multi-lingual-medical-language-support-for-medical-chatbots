"""Reclassify existing multilingual CSV without repeating paid API requests.

Default output uses a separate filename so the original remains untouched.
"""
from __future__ import annotations
import argparse
import csv
from pathlib import Path
from tools.evaluate_multilingual import COLS, examine_response

ROOT=Path(__file__).resolve().parents[1]

def main(argv=None):
    parser=argparse.ArgumentParser(description="Reclassify an existing MedBridge-AI evaluation CSV offline")
    parser.add_argument("--input", type=Path, default=ROOT / "evaluation" / "multilingual_results.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation" / "multilingual_results_reclassified.csv")
    args=parser.parse_args(argv)
    if args.input.resolve() == args.output.resolve():
        parser.error("Output must differ from input to preserve the original evaluation baseline")
    with args.input.open("r", encoding="utf-8-sig", newline="") as f:
        rows=list(csv.DictReader(f))
    changes=[]
    for row in rows:
        behavior,cited=examine_response(row.get("response", ""),row.get("expected_source") or None)
        if (row.get("observed_behavior"),row.get("cited_expected_source"))!=(behavior,cited):
            changes.append((row.get("id","?"),row.get("observed_behavior",""),behavior))
        row["observed_behavior"]=behavior
        row["cited_expected_source"]=cited
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig",newline="") as f:
        fields=list(rows[0].keys()) if rows else COLS
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader();writer.writerows(rows)
    print(f"Read {len(rows)} rows. Classification changes: {len(changes)}")
    for case,old,new in changes:print(f"  {case}: {old} -> {new}")
    print(f"Saved: {args.output}")
    print("Labels indicate software behavior, not clinical correctness.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
