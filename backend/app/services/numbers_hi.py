"""
Hindi number words, Devanagari digits, and spoken fractions.

Supports:
- ASCII digits ("2", "15") and Devanagari digits ("२", "१५")
- Cardinal words in Roman & Devanagari ("ek"/"एक"=1 .. "das"/"दस"=10, etc.)
- Spoken fractions:
  - aadha / आधा = 0.5
  - dedh / डेढ़ = 1.5
  - dhai / ढाई = 2.5
  - sava / सवा = 1.25 (or "sava X" = X + 0.25)
  - saadhe X / साढ़े X = X + 0.5 (e.g. "saadhe teen" = 3.5)
  - paune X / पौने X = X - 0.25 (e.g. "paune do" = 1.75)
"""

from __future__ import annotations

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

CARDINALS: dict[str, int] = {
    "ek": 1,
    "एक": 1,
    "do": 2,
    "दो": 2,
    "teen": 3,
    "तीन": 3,
    "chaar": 4,
    "char": 4,
    "चार": 4,
    "paanch": 5,
    "panch": 5,
    "पाँच": 5,
    "पांच": 5,
    "chhah": 6,
    "chhe": 6,
    "छह": 6,
    "छे": 6,
    "saat": 7,
    "sat": 7,
    "सात": 7,
    "aath": 8,
    "ath": 8,
    "आठ": 8,
    "nau": 9,
    "नौ": 9,
    "das": 10,
    "दस": 10,
    "gyarah": 11,
    "ग्यारह": 11,
    "barah": 12,
    "बारह": 12,
    "pandrah": 15,
    "पंद्रह": 15,
    "bees": 20,
    "बीस": 20,
    "pachchees": 25,
    "pachis": 25,
    "पच्चीस": 25,
    "tees": 30,
    "तीस": 30,
    "chalis": 40,
    "चालीस": 40,
    "pachaas": 50,
    "पचास": 50,
    "saath": 60,
    "साठ": 60,
    "sattar": 70,
    "सत्तर": 70,
    "assi": 80,
    "अस्सी": 80,
    "nabbe": 90,
    "नब्बे": 90,
    "sau": 100,
    "सौ": 100,
}

STANDALONE_FRACTIONS: dict[str, float] = {
    "aadha": 0.5,
    "adha": 0.5,
    "आधा": 0.5,
    "dedh": 1.5,
    "डेढ़": 1.5,
    "डेढ": 1.5,
    "dhai": 2.5,
    "ढाई": 2.5,
    "sava": 1.25,
    "sawa": 1.25,
    "सवा": 1.25,
}

_PREFIX_SAADHE = {"saadhe", "sadhe", "साढ़े", "साढे"}
_PREFIX_SAVA = {"sava", "sawa", "सवा"}
_PREFIX_PAUNE = {"paune", "पौने"}


def normalise_devanagari_digits(text: str) -> str:
    """Replace Devanagari digits (०-९) with ASCII digits (0-9)."""
    return text.translate(_DEVANAGARI_DIGITS)


def _parse_base(token: str) -> int | float | None:
    """Parse a single non-prefixed numeric token (digit or cardinal word)."""
    t = normalise_devanagari_digits(token.strip().lower())
    if t in CARDINALS:
        return CARDINALS[t]
    if t in STANDALONE_FRACTIONS:
        return STANDALONE_FRACTIONS[t]
    try:
        val = float(t)
        return int(val) if val.is_integer() and "." not in t else val
    except ValueError:
        return None


def parse_hindi_number(text: str) -> int | float | None:
    """
    Parse a Hindi number expression (words, fractions, ASCII or Devanagari digits).
    Returns int for whole numbers, float for fractions, or None if unparseable.
    """
    cleaned = " ".join(normalise_devanagari_digits(text).strip().lower().split())
    if not cleaned:
        return None

    parts = cleaned.split()
    if len(parts) == 1:
        return _parse_base(parts[0])

    if len(parts) == 2:
        prefix, rest = parts
        base = _parse_base(rest)
        if base is not None:
            if prefix in _PREFIX_SAADHE:
                return base + 0.5
            if prefix in _PREFIX_SAVA:
                return base + 0.25
            if prefix in _PREFIX_PAUNE:
                return base - 0.25

    return None
