"""Language selection for MedBridge-AI (not clinical meaning assessment).

Keep the interface dropdown as a DEFAULT. Explicit patient instructions and a
clearly identifiable message language override that default. Unclear text uses
the dropdown. This is a lightweight rule set, not a clinical language detector.
"""
from __future__ import annotations

import re

LANGUAGE_UI_MAP = {
    "English": "English",
    "Arabic": "Arabic",
    "Arabic (العربية)": "Arabic",
    "French": "French",
    "French (Français)": "French",
    "Spanish": "Spanish",
    "Spanish (Español)": "Spanish",
}

# The most recent clear instruction to respond in a language wins.
LANGUAGE_LABEL = (
    r"english|anglais|ingl[eé]s|الإنجليزية|بالإنجليزية|"
    r"french|fran[cç]ais|franc[eé]s|الفرنسية|بالفرنسية|"
    r"spanish|espagnol|espa[nñ]ol|الإسبانية|بالإسبانية|"
    r"arabic|arabe|[aá]rabe|العربية|بالعربية"
)
REQUEST = re.compile(
    rf"(?:\b(?:answer|respond|reply|explain|translate|write|say|speak|"
    rf"r[eé]ponds?|r[eé]pondez|explique(?:z)?|responde|contesta|explica)\b)"
    rf"[^.!?\n]{{0,75}}?\b(?:in|into|en)\s+(?P<language>{LANGUAGE_LABEL})\b",
    re.IGNORECASE,
)
ARABIC_REQUEST = re.compile(
    r"(?:رد|جاوب|أجب|اشرح|اكتب|ترجم).{0,28}?(بالإنجليزية|بالفرنسية|بالإسبانية|بالعربية)",
    re.UNICODE,
)

FRENCH_STRONG = re.compile(
    r"\b(?:qu['’]est-ce|est-ce|pourquoi|comment|peut-on|pouvez-vous|"
    r"quelle?s?|quels?|je|j['’]ai|vous|nous|avec|sans|sont|"
    r"hypertension|art[eé]rielle|d[eé]clencheurs?|sympt[oô]mes?|l['’]asthme|"
    r"s['’]il|expliquer|pression)\b",
    re.IGNORECASE,
)
SPANISH_STRONG = re.compile(
    r"\b(?:qu[eé]|c[oó]mo|cu[aá]les?|por qu[eé]|"
    r"tengo|tiene|tenemos|puede|puedo|cu[aá]ndo|"
    r"presi[oó]n|arterial|s[ií]ntomas?|desencadenantes?|"
    r"medicamentos?|explicar|expl[ií]came|tambi[eé]n|"
    r"est[aá]|estoy|sangre)\b",
    re.IGNORECASE,
)
ENGLISH_STRONG = re.compile(
    r"\b(?:what|why|how|when|where|which|does|do|can|could|"
    r"should|would|have|please|explain|blood|pressure|headache|"
    r"symptoms?|hypertension|asthma|medication)\b",
    re.IGNORECASE,
)
ARABIC_SCRIPT = re.compile(r"[\u0621-\u064a\u066e-\u06d3]")


def _resolve_label(label: str) -> str | None:
    label = label.casefold()
    if any(t in label for t in ("french", "fran", "الفرنسية")):
        return "French"
    if any(t in label for t in ("spanish", "esp", "الإسبانية")):
        return "Spanish"
    if any(t in label for t in ("arabic", "arab", "العربية")):
        return "Arabic"
    if any(t in label for t in ("english", "angl", "ingl", "الإنجليزية")):
        return "English"
    return None


def resolve_response_language(selected_language: str, message: str) -> str:
    """Use explicit instruction > clear message language > UI default.

    Ambiguous and short mixed-language content deliberately keeps the default.
    This helper does not translate, change, or medically interpret patient text.
    """
    default = LANGUAGE_UI_MAP.get(selected_language, "English")
    question = message if isinstance(message, str) else ""
    if not question.strip():
        return default

    explicit = list(REQUEST.finditer(question))
    if explicit:
        return _resolve_label(explicit[-1].group("language")) or default
    arabic_explicit = ARABIC_REQUEST.search(question)
    if arabic_explicit:
        return _resolve_label(arabic_explicit.group(1)) or default
    arabic_first = re.search(
        r"(بالإنجليزية|بالفرنسية|بالإسبانية|بالعربية).{0,28}(?:رد|جاوب|أجب|اشرح|اكتب|ترجم)",
        question, re.UNICODE)
    if arabic_first:
        return _resolve_label(arabic_first.group(1)) or default

    if ARABIC_SCRIPT.search(question):
        return "Arabic"
    if "¿" in question or "¡" in question:
        return "Spanish"

    scores = {
        "French": len(FRENCH_STRONG.findall(question)),
        "Spanish": len(SPANISH_STRONG.findall(question)),
        "English": len(ENGLISH_STRONG.findall(question)),
    }
    # Detect clear sentences; don't classify short fragments or common words.
    best = sorted(scores, key=lambda key: scores[key], reverse=True)
    if scores[best[0]] >= 2 and scores[best[0]] > scores[best[1]]:
        return best[0]
    # A single highly indicative French / Spanish question opening works.
    if re.search(r"^\s*(?:qu['’]est-ce|est-ce que|peut-on|pourquoi|"
                 r"comment\s+(?:puis|peut|faire)|quelle?s?\s+)", question, re.I):
        return "French"
    if re.search(r"^\s*(?:qu[eé]\s+|c[oó]mo\s+|cu[aá]les?\s+|"
                 r"por qu[eé]\s+)", question, re.I):
        return "Spanish"
    return default
