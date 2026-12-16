"""Source-life-cycle policy for the MedBridge-AI *research* PDF corpus.

This policy is intentionally narrow. The old blood-pressure fact sheet contains
classification guidance inconsistent with the 2025 AHA/ACC adult standard.
Filtering a source does not delete its embeddings; backup and audit remain possible.
"""
from __future__ import annotations
from pathlib import Path

RETIRED_SOURCES = frozenset({"WES09-DASH-HBP.pdf"})
CURRENT_BP_PDF = "AHA-HBP-Categories-2025.pdf"
CURRENT_BP_SOURCE_URL = (
    "https://www.heart.org/en/-/media/Files/Health-Topics/"
    "High-Blood-Pressure/HBP-rainbow-chart-English.pdf"
)


def is_retired(source: object) -> bool:
    return Path(str(source or "")).name in RETIRED_SOURCES


def active_source_where() -> dict:
    """Chroma metadata filter so obsolete passages cannot crowd active hits."""
    # One document for now; $ne is supported in Chroma metadata where filters.
    return {"source": {"$ne": next(iter(RETIRED_SOURCES))}}
