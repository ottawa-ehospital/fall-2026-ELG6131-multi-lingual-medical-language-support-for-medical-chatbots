"""Small, transparent language signals for MedBridge AI.

These rules are for a classroom prototype, NOT validated language detection.
Romanized Arabic is ambiguous, so unknown phrases may still be labelled English.
The original message, including numbers and negations, must never be rewritten.
"""

import re

ARABIC_SCRIPT = re.compile(r"[\u0600-\u06FF]")
LATIN_SCRIPT = re.compile(r"[A-Za-z]")

# A few illustrative expressions for a future labelled test dataset.
# Not a substitute for a language-identification model or dialect review.
_ROMANIZED_PATTERNS = (
    r"\b(?:3andi|3ndi|andi|\u00e0ndi)\b",
    r"\b(?:alam\s+(?:fi\s+)?(?:al)?sadr|suda3|sodaa|dayq\s+alnafas)\b",
    r"\b(?:ma\s+fi|mashi|shlon|shino)\b",
)


def detect_language(message: str) -> str:
    """Return english, arabic, mixed, arabic_transliterated or unknown."""
    if not isinstance(message, str) or not message.strip():
        return "unknown"

    has_arabic = bool(ARABIC_SCRIPT.search(message))
    has_latin = bool(LATIN_SCRIPT.search(message))

    if has_arabic and has_latin:
        return "mixed"
    if has_arabic:
        return "arabic"
    if not has_latin:
        return "unknown"

    if any(re.search(pattern, message, flags=re.IGNORECASE) for pattern in _ROMANIZED_PATTERNS):
        return "arabic_transliterated"
    return "english"
