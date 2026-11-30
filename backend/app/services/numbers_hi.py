"""Spoken Hindi count words ("do bete" = 2 sons)."""
from __future__ import annotations

from .glossary import fold

_COUNTS = {
    1: ("ek", "एक"),
    2: ("do", "दो"),
    3: ("teen", "तीन"),
    4: ("char", "chaar", "चार"),
    5: ("paanch", "panch", "पांच", "पाँच"),
    6: ("chhe", "chhah", "chah", "छह", "छः", "छे"),
    7: ("saat", "सात"),
    8: ("aath", "आठ"),
    9: ("nau", "नौ"),
    10: ("das", "दस"),
}

COUNT_WORDS = {fold(word): n for n, words in _COUNTS.items() for word in words}


def parse_count(token: str) -> int | None:
    """1..20 for a count word or digit (Roman or Devanagari digits), else None."""
    t = fold(token)
    if t in COUNT_WORDS:
        return COUNT_WORDS[t]
    if t.isdigit():
        n = int(t)  # int() understands Devanagari digits too
        return n if 1 <= n <= 20 else None
    return None


CARDINALS = COUNT_WORDS

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def normalise_devanagari_digits(text: str) -> str:
    """Convert Devanagari digits (०-९) to ASCII digits (0-9)."""
    return text.translate(_DEVANAGARI_DIGITS)


def parse_hindi_number(text: str) -> int | float | None:
    """Parse Hindi number words, fractions (dedh, dhai, saadhe, sava, paune), or digits."""
    t = normalise_devanagari_digits(fold(text))
    if not t:
        return None
    if t in ("dedh", "डेढ़", "डेढ"):
        return 1.5
    if t in ("dhai", "dhaai", "ढाई"):
        return 2.5
    if t in ("sava", "सवा"):
        return 1.25
    parts = t.split()
    if len(parts) == 2:
        prefix, base_str = parts
        base = parse_count(base_str)
        if base is not None:
            if prefix in ("saadhe", "sadhe", "साढ़े", "साढे"):
                return base + 0.5
            if prefix in ("sava", "सवा"):
                return base + 0.25
            if prefix in ("paune", "पौने"):
                return base - 0.25
    return parse_count(t)
