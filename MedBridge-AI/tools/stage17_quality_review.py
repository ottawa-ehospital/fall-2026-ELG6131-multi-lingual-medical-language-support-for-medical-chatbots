"""Read-only evaluation CSV audit; no API requests or medical scoring.

Looks for stale indexed source names, uncited bullet lines, and known Spanish
word leakage in Arabic replies. User must still independently review claims.
"""
from __future__ import annotations
import argparse
import csv
from pathlib import Path
from backend.chatbot import every_medical_bullet_cited
from backend.language_quality import arabic_reply_contains_spanish
from rag_service.source_policy import RETIRED_SOURCES


def review_row(row: dict) -> list[str]:
    response = row.get('response','') or ''
    findings = []
    if any(name in response for name in RETIRED_SOURCES):
        findings.append('retired_source_cited')
    if response and row.get('observed_behavior') == 'sourced' and not every_medical_bullet_cited(response):
        findings.append('medical_bullet_without_marker')
    if 'Arabic' in (row.get('language') or '') and arabic_reply_contains_spanish(response, row.get('question') or ''):
        findings.append('unexpected_spanish_in_arabic')
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit saved multilingual evaluation CSV without API calls')
    parser.add_argument('--csv',default='evaluation/multilingual_results.csv')
    args = parser.parse_args()
    path = Path(args.csv)
    if not path.exists():
        print(f'CSV not found: {path}')
        return 2
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        rows = list(csv.DictReader(f))
    flagged = [(row.get('id') or row.get('case_id') or '<unknown>', review_row(row)) for row in rows]
    flagged = [(id_, items) for id_, items in flagged if items]
    print(f'Stage 17 document/language audit: {len(rows)} cases checked, {len(flagged)} flagged.')
    for id_, items in flagged:
        print('  '+id_+': '+', '.join(items))
    print('Not a clinical accuracy assessment. Review the cited PDF passages and medical claims manually.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
