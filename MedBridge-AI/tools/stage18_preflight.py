"""Read-only Stage 18 readiness and current-source expectation checker.

Does not display PDF text, prompts, API keys or patient data; no API requests.
"""
from collections import Counter
from pathlib import Path
from tools.evaluate_multilingual import load_cases

CHART = 'AHA-HBP-Categories-2025.pdf'
MANAGEMENT = 'AHA-HBP-Management-2026.pdf'
OLD = 'WES09-DASH-HBP.pdf'

def validate_cases(cases):
    if len(cases) != 19:
        return False, 'Expected the original 19 test cases'
    for case in cases:
        srcs = [case.get('expected_source')] + list(case.get('acceptable_sources') or [])
        if OLD in srcs:
            return False, f"Retired source still accepted by {case['id']}"
        if case['group'] == 'negation' and MANAGEMENT not in srcs:
            return False, f"Negation requires supported symptom guidance in {case['id']}"
    return True, 'Current source expectations OK; 19 cases preserved'

def main():
    cases=load_cases()
    ok, msg=validate_cases(cases)
    print(msg)
    try:
        from rag_service.engine import PROJECT_ROOT, get_collection
        base=PROJECT_ROOT / 'rag_service' / 'documents'
        data=get_collection().get(include=['metadatas'])
        counts=Counter((m or {}).get('source','') for m in (data.get('metadatas') or []))
    except (ImportError,ValueError,RuntimeError,OSError,KeyError) as exc:
        print('Could not inspect local ChromaDB:',type(exc).__name__)
        return 2
    for f in [CHART, MANAGEMENT, '20-HL-8121WhatisAsthma.pdf']:
        print(f'{f}: indexed={counts.get(f,0)} passages; pdf_exists={(base/f).is_file()}')
        if not (counts.get(f,0)>0 and (base/f).is_file()): ok=False
    print(f'{OLD}: stored={counts.get(OLD,0)} (retired from retrieval by Stage 17 policy)')
    print('READY for 19-case Stage 18 evaluation.' if ok else 'NOT READY: fix source indexing or dataset before live evaluation.')
    print('This does not verify medical truth, translation quality, or citation claim support.')
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
