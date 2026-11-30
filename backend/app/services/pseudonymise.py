"""
Optional name pseudonymisation before sending transcripts to external LLMs (SECURITY.md §3).
Maps capitalised proper names to P1, P2, ... and restores them on the structured output.
"""

from __future__ import annotations

import re
from typing import Any

from app.services.fallback_parser import _NON_NAME_WORDS
from app.services.glossary import GLOSSARY
from app.services.numbers_hi import CARDINALS


def pseudonymise_text(text: str) -> tuple[str, dict[str, str]]:
    """
    Replace likely proper names with P1, P2, ...
    Returns (masked_text, {placeholder: original_name}).
    """
    mapping: dict[str, str] = {}
    reverse: dict[str, str] = {}
    counter = 1

    def _replace(match: re.Match[str]) -> str:
        nonlocal counter
        word = match.group(0)
        wl = word.lower()
        if wl in _NON_NAME_WORDS or wl in GLOSSARY or wl in CARDINALS:
            return word
        if word in reverse:
            return reverse[word]
        placeholder = f"P{counter}"
        counter += 1
        mapping[placeholder] = word
        reverse[word] = placeholder
        return placeholder

    # Match capitalised words (skipping sentence-initial common pronouns handled by _NON_NAME_WORDS)
    masked = re.sub(r"\b[A-Z][a-z]{2,}\b", _replace, text)
    return masked, mapping


def depseudonymise_dict(data: dict[str, Any], mapping: dict[str, str]) -> dict[str, Any]:
    """Restore P1, P2, ... placeholders in extracted persons back to original names."""
    if not mapping:
        return data
    for p in data.get("persons", []):
        name = p.get("name")
        if isinstance(name, str) and name in mapping:
            p["name"] = mapping[name]
    return data
