"""Unit tests for the speaker-relative kinship glossary (TESTING.md §2.2)."""

import pytest

from app.services.glossary import relation_label_hi, resolve_relation


@pytest.mark.parametrize(
    ("speaker", "term", "expected"),
    [
        ("patni", "saas", "mother"),
        ("patni", "sasur", "father"),
        ("patni", "devar", "brother"),
        ("patni", "nanad", "sister"),
        ("patni", "beta", "son"),
        ("patni", "pota", "grandson_via_son"),
        ("beta_beti", "maa", "wife"),
        ("beta_beti", "dada", "father"),
        ("beta_beti", "bhai", "son"),
        ("patni", "unknown_word", "other"),
        ("beta_beti", "unknown_word", "other"),
        ("anya", "unknown_word", "other"),
    ],
)
def test_resolve_relation_table(speaker: str, term: str, expected: str) -> None:
    assert resolve_relation(speaker, term) == expected


@pytest.mark.parametrize(
    ("speaker", "term", "expected"),
    [
        ("patni", "सास", "mother"),
        ("patni", "ससुर", "father"),
        ("patni", "देवर", "brother"),
        ("patni", "ननद", "sister"),
        ("patni", "बेटा", "son"),
        ("patni", "पोता", "grandson_via_son"),
        ("beta_beti", "माँ", "wife"),
        ("beta_beti", "दादा", "father"),
        ("beta_beti", "भाई", "son"),
        ("patni", "  Saas  ", "mother"),
    ],
)
def test_resolve_relation_devanagari_and_case(speaker: str, term: str, expected: str) -> None:
    assert resolve_relation(speaker, term) == expected


def test_relation_label_hi_known_and_fallback() -> None:
    assert relation_label_hi("son") == "बेटा"
    assert relation_label_hi("mother") == "माँ"
    assert relation_label_hi("nonexistent") == "अन्य"
