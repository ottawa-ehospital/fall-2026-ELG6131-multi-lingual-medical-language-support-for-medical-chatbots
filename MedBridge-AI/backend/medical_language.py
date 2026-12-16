"""Conservative medical wording hints for an English/Arabic proof-of-concept.

Only finds vocabulary candidates in unmodified input. A match does NOT prove
that someone has a symptom: it could be negated, hypothetical or quoted.
"""

from dataclasses import dataclass
import re

from .language import detect_language

# Small demonstration glossary, to be expanded and reviewed for the project.
GLOSSARY = {
    "headache": ("headache", "صداع", "راسي يعورني", "suda3", "sodaa"),
    "chest pain": ("chest pain", "ألم في الصدر", "الم في الصدر", "صدري يعورني", "alam fi alsadr"),
    "breathing difficulty": ("difficulty breathing", "shortness of breath", "ضيق التنفس", "ضيق تنفس", "نفسي ضايق", "dayq alnafas"),
    "fever": ("fever", "حمى", "حرارة", "harara"),
    "dizziness": ("dizzy", "dizziness", "دوخة", "دوار", "daykha"),
}


@dataclass(frozen=True)
class MedicalLanguageResult:
    original_text: str
    language: str
    topic_hints: tuple[str, ...]


def analyze_medical_language(text: str) -> MedicalLanguageResult:
    """Classify surface language and find topic vocabulary without altering text."""
    found = []
    for concept, expressions in GLOSSARY.items():
        for expression in expressions:
            if re.search(r"(?<!\w)" + re.escape(expression) + r"(?!\w)", text, re.IGNORECASE):
                found.append(concept)
                break
    return MedicalLanguageResult(
        original_text=text,
        language=detect_language(text),
        topic_hints=tuple(found),
    )
