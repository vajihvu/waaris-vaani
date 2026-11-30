"""Unit tests for Hindi number words, fractions, and Devanagari digits (TESTING.md §2.3)."""

import pytest

from app.services.numbers_hi import normalise_devanagari_digits, parse_hindi_number


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ek", 1),
        ("do", 2),
        ("teen", 3),
        ("chaar", 4),
        ("paanch", 5),
        ("एक", 1),
        ("दो", 2),
        ("तीन", 3),
        ("saadhe teen", 3.5),
        ("साढ़े तीन", 3.5),
        ("dedh", 1.5),
        ("डेढ़", 1.5),
        ("dhai", 2.5),
        ("ढाई", 2.5),
        ("sava", 1.25),
        ("sava do", 2.25),
        ("paune do", 1.75),
        ("पौने तीन", 2.75),
        ("2", 2),
        ("२", 2),
        ("१५", 15),
        ("not_a_number", None),
        ("", None),
    ],
)
def test_parse_hindi_number(text: str, expected: int | float | None) -> None:
    assert parse_hindi_number(text) == expected


def test_normalise_devanagari_digits() -> None:
    assert normalise_devanagari_digits("२०२६") == "2026"
    assert normalise_devanagari_digits("२ बेटे") == "2 बेटे"
