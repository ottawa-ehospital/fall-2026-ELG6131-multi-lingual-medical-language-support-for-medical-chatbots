"""Narrow output-language QA for the university research prototype.

Only known third-language leakage is flagged. This is not an automatic Arabic
fluency checker. Preserve intentionally quoted foreign words from the user's
original question and medically conventional Latin units such as mmHg.
"""
from __future__ import annotations
import re

# Confirmed leak plus unmistakable Spanish grammatical tokens. Avoid ordinary
# abbreviations, person names, medication names, and short/ambiguous words.
UNEXPECTED_SPANISH = re.compile(
    r"(?<![\w])(?:considera|entonces|aunque|tambi[eé]n|"
    r"porqu[eé]|presi[oó]n|medicamento)(?![\w])", re.I
)


def arabic_reply_contains_spanish(reply: str, question: str = "") -> bool:
    """Only flag Spanish words not already supplied by the user."""
    if not isinstance(reply, str):
        return False
    user_words = {m.group(0).casefold() for m in UNEXPECTED_SPANISH.finditer(question or "")}
    return any(m.group(0).casefold() not in user_words for m in UNEXPECTED_SPANISH.finditer(reply))
