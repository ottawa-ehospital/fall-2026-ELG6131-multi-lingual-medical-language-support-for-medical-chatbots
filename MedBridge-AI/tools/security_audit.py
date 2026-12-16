"""Read-only local MedBridge-AI privacy/security hygiene check.

Runs offline. NEVER prints any credential, chat text, or saved review content.
Findings are actionable hints, not proof of security or compliance.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

EXCLUDE_DIRS = {'.git', '.venv', 'venv', '__pycache__', 'node_modules', 'storage'}
TEXT_EXTS = {'.py', '.toml', '.ini', '.txt', '.md', '.json', '.yaml', '.yml', '.env'}
# Match an apparent literal key, not documentation that mentions the prefix.
KEY_PATTERN = re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{35,}")
REQUIRED_IGNORE = ('.streamlit/secrets.toml', '.env', 'evaluation/*.csv', 'rag_service/storage/')


def audit_project(project_root: Path) -> list[tuple[str,str]]:
    root = project_root.resolve()
    issues: list[tuple[str,str]] = []
    ignored_file = root / '.gitignore'
    if not ignored_file.is_file():
        issues.append(('WARN', 'No .gitignore; protect local secrets, RAG storage and CSV exports before any Git upload'))
        rules = ''
    else:
        rules = ignored_file.read_text(encoding='utf-8', errors='replace')
    for item in REQUIRED_IGNORE:
        if item not in rules:
            issues.append(('WARN', 'Review .gitignore protection for ' + item))
    for suspect in ('Secret Key.txt', 'SecretKey.txt', 'secret-key.txt', 'api_key.txt'):
        if (root / suspect).is_file():
            issues.append(('HIGH', f'Unprotected key-like filename at project root: {suspect}'))
    for p in root.rglob('*'):
        if not p.is_file() or any(part in EXCLUDE_DIRS for part in p.relative_to(root).parts):
            continue
        if p.suffix.casefold() not in TEXT_EXTS or p.stat().st_size > 1024*1024:
            continue
        if p.name == 'secrets.toml':
            # Avoid opening this file even for inspection. It should remain local.
            continue
        try:
            content=p.read_text(encoding='utf-8', errors='replace')
        except OSError:
            issues.append(('WARN', f'Could not inspect {p.relative_to(root)}'))
            continue
        if KEY_PATTERN.search(content):
            issues.append(('HIGH', f'Possible embedded API credential in {p.relative_to(root)} — rotate/remove it'))
    if (root / '.streamlit' / 'secrets.toml').exists():
        issues.append(('INFO', 'Local secrets.toml exists; confirm it is never committed or shared'))
    if (root / 'evaluation').exists():
        issues.append(('INFO', 'Evaluation files may contain sensitive text; use fictional cases and avoid public uploads'))
    if not issues:
        issues.append(('INFO', 'No issues detected by the narrow offline audit; manual review is still required'))
    return issues


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    print('MedBridge-AI local security hygiene audit — no secrets or messages displayed')
    for level, message in audit_project(root):
        print(f'[{level}] {message}')
    print('Reminder: check Git history, environment variables, deployment permissions, and provider retention separately.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
