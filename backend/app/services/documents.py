"""
Checklist and draft Hindi affidavit generators (BACKEND.md §9).
Every output carries the 'draft, verify before use, not legal advice' notice.
"""

from __future__ import annotations

import html
from typing import Any

from app.models import Case, PersonRow
from app.services.glossary import relation_label_hi

_SPEAKER_LABELS_HI: dict[str, str] = {
    "patni": "पति",
    "beta_beti": "पिता",
    "anya": "परिजन",
}


def build_checklist(persons: list[PersonRow]) -> list[dict[str, Any]]:
    """Derive document checklist items from the extracted persons (BACKEND.md §9)."""
    items: list[dict[str, Any]] = [
        {"id": "c1", "text_hi": "मृत्यु प्रमाणपत्र", "required": True, "category": "always"},
        {
            "id": "c2",
            "text_hi": "आवेदक के आधार कार्ड की प्रति",
            "required": True,
            "category": "always",
        },
        {
            "id": "c3",
            "text_hi": "राशन कार्ड या परिवार रजिस्टर की नकल",
            "required": True,
            "category": "always",
        },
        {"id": "c4", "text_hi": "रिश्ते का प्रमाण", "required": True, "category": "always"},
        {
            "id": "c5",
            "text_hi": "बैंक पासबुक या बीमा पॉलिसी (यदि लागू हो)",
            "required": False,
            "category": "always",
        },
        {"id": "c6", "text_hi": "पासपोर्ट साइज़ फोटो", "required": True, "category": "always"},
    ]

    idx = 7
    for p in persons:
        if p.heir_class in ("I", "II"):
            who = p.name or relation_label_hi(p.relation_to_deceased)
            rel_hi = relation_label_hi(p.relation_to_deceased)
            items.append(
                {
                    "id": f"c{idx}",
                    "text_hi": f"{who} ({rel_hi}) के आधार की प्रति",
                    "required": True,
                    "category": "per_heir",
                }
            )
            idx += 1

        if p.relation_to_deceased == "daughter" and p.marital_status == "married":
            who = p.name or "विवाहित बेटी"
            items.append(
                {
                    "id": f"c{idx}",
                    "text_hi": f"{who} के विवाह पते का प्रमाण (कार्यालय द्वारा माँगे जाने पर)",
                    "required": False,
                    "category": "per_heir",
                }
            )
            idx += 1

        if p.flagged:
            who = p.name or relation_label_hi(p.relation_to_deceased)
            items.append(
                {
                    "id": f"c{idx}",
                    "text_hi": f"ऑपरेटर सत्यापित करें: {who}",
                    "required": True,
                    "category": "flagged",
                }
            )
            idx += 1

    return items


def build_affidavit_text(case: Case, persons: list[PersonRow]) -> str:
    """Fill the Hindi draft affidavit template from case & persons (BACKEND.md §9)."""
    declarant_name = "______"
    for p in persons:
        if case.speaker_relation == "patni" and p.relation_to_deceased == "wife" and p.name:
            declarant_name = p.name
            break

    declarant_rel = _SPEAKER_LABELS_HI.get(case.speaker_relation, "परिजन")
    deceased_name = case.deceased_name or "______"

    heir_rows: list[str] = []
    class_i = [p for p in persons if p.heir_class == "I"]
    for i, p in enumerate(class_i, start=1):
        pname = p.name or "(नाम अज्ञात)"
        rel = relation_label_hi(p.relation_to_deceased)
        heir_rows.append(f"   {i}. {pname} — {rel} (प्रथम श्रेणी वारिस)")

    if not heir_rows:
        heir_rows.append("   (कोई प्रथम श्रेणी वारिस दर्ज नहीं — ऑपरेटर जाँच करें)")

    heir_block = "\n".join(heir_rows)

    return (
        "शपथ पत्र (प्रारूप - केवल तैयारी हेतु)\n\n"
        f"मैं, {declarant_name}, निवासी ______, शपथपूर्वक कथन करती/करता हूँ कि:\n\n"
        f"1. मेरे {declarant_rel} स्वर्गीय {deceased_name} का देहांत ______ को हुआ।\n"
        "2. उनके विधिक उत्तराधिकारी निम्नलिखित हैं:\n"
        f"{heir_block}\n"
        "3. उपरोक्त के अतिरिक्त उनका कोई अन्य उत्तराधिकारी नहीं है।\n"
        "4. उपरोक्त कथन मेरी जानकारी में सत्य हैं।\n\n"
        "दिनांक: ______          हस्ताक्षर: ______\n\n"
        "⚠ यह एक प्रारूप है। ऑपरेटर/अधिवक्ता द्वारा सत्यापन आवश्यक है। यह कानूनी सलाह नहीं है।"
    )


def build_affidavit_html(case: Case, persons: list[PersonRow]) -> str:
    """Render an escaped, print-ready HTML draft affidavit (SECURITY.md §4)."""
    escaped = html.escape(build_affidavit_text(case, persons))
    return (
        "<!doctype html><html lang='hi'><head><meta charset='utf-8'>"
        "<title>शपथ पत्र (प्रारूप) - वारिस वाणी</title>"
        "<style>body{font-family:'Noto Sans Devanagari',sans-serif;max-width:720px;"
        "margin:32px auto;padding:16px;line-height:1.7;font-size:16px;}"
        ".banner{background:#fff7ed;border:2px solid #ef4444;padding:10px 14px;"
        "margin-bottom:20px;font-weight:600;}"
        "pre{white-space:pre-wrap;font-family:inherit;}</style></head><body>"
        "<div class='banner'>⚠ यह एक प्रारूप है। ऑपरेटर/अधिवक्ता द्वारा सत्यापन आवश्यक है। "
        "यह कानूनी सलाह नहीं है।</div>"
        f"<pre>{escaped}</pre>"
        "</body></html>"
    )
