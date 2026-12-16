"""Read-only baseline-vs-Stage18 software behavior comparison. No API calls."""
import argparse, csv
from pathlib import Path

def load(path):
    with Path(path).open('r',encoding='utf-8-sig',newline='') as f:
        return {row['id']:row for row in csv.DictReader(f)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--before',default='evaluation/multilingual_results_pre_stage18.csv')
    p.add_argument('--after',default='evaluation/multilingual_results_stage18.csv')
    args=p.parse_args()
    try: before,after=load(args.before),load(args.after)
    except (OSError,KeyError) as exc:
        print('Cannot compare CSVs:',exc)
        return 2
    print(f'Before cases: {len(before)}; after cases: {len(after)}')
    for cid in sorted(set(before)|set(after)):
        a,b=before.get(cid),after.get(cid)
        if not a or not b:
            print(f'  {cid}: case missing from one evaluation')
        elif a.get('observed_behavior')!=b.get('observed_behavior') or a.get('response')!=b.get('response'):
            print(f"  {cid}: behaviour {a.get('observed_behavior')} -> {b.get('observed_behavior')}; text changed={a.get('response')!=b.get('response')}")
    print('Source file expectations changed between runs: compare citations, not old yes/no columns.')
    print('New answers require NEW human review; earlier review scores cannot be reused.')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
