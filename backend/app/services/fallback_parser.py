"""
Offline rule-based family narration extractor (BACKEND.md §5).

Used when no LLM key is configured or as a fallback on LLM timeout/error.
Outputs the exact same dict schema as the LLM extraction prompt (AI_VOICE_DESIGN.md §3).
All fallback-extracted persons receive confidence = 0.6.
"""

from __future__ import annotations

import re
from typing import Any

from app.services.domain import SpeakerRelation
from app.services.glossary import GLOSSARY, resolve_relation
from app.services.numbers_hi import CARDINALS, normalise_devanagari_digits


class AudioUnclear(Exception):
    """Raised when the transcript is too short or unintelligible."""


# ---- Escalation keyword tables (BACKEND.md §7) ----
_ESCALATION_PATTERNS: list[tuple[str, list[str]]] = [
    ("adopted", ["god liya", "godh liya", "dattak", "adopted", "गोद लिया", "दत्तक"]),
    (
        "second_marriage",
        ["dusri shaadi", "doosri shaadi", "pehli patni", "do patni", "दूसरी शादी", "पहली पत्नी"],
    ),
    (
        "other_religion",
        ["musalman", "muslim", "isai", "christian", "parsi", "मुसलमान", "ईसाई", "पारसी"],
    ),
    ("will", ["vasiyat", "wasiyat", "वसीयत"]),
    ("dispute", ["jhagda", "vivad", "case chal raha", "court case", "झगड़ा", "विवाद"]),
    ("missing_person", ["laapata", "lapata", "pata nahi kahan", "लापता"]),
]

# Devanagari -> Roman mapping for common kinship, number, and status words
_DEVANAGARI_WORD_MAP: dict[str, str] = {
    "मेरे": "mere",
    "मेरी": "meri",
    "हम": "hum",
    "हमारी": "hamari",
    "उनकी": "unki",
    "उनके": "unke",
    "उसकी": "uski",
    "उसके": "uske",
    "जिसकी": "jiski",
    "जिसके": "jiske",
    "मैं": "main",
    "नाम": "naam",
    "का": "ka",
    "की": "ki",
    "के": "ke",
    "में": "mein",
    "और": "aur",
    "तथा": "tatha",
    "एक": "ek",
    "दो": "do",
    "तीन": "teen",
    "चार": "chaar",
    "पाँच": "paanch",
    "पांच": "paanch",
    "जी": "ji",
    "हैं": "hain",
    "है": "hai",
    "अभी": "abhi",
    "नहीं": "nahi",
    "रहे": "rahe",
    "रही": "rahi",
    "गुज़र": "guzar",
    "गुजर": "guzar",
    "गए": "gaye",
    "गया": "gaya",
    "गई": "gayi",
    "स्वर्गवासी": "swargwasi",
    "पहले": "pehle",
    "ही": "hi",
    "शादी": "shaadi",
    "हुई": "hui",
    "बड़ा": "bada",
    "बड़े": "bade",
    "छोटा": "chhota",
    "छोटे": "chhote",
    "बच्चे": "bachche",
    "भाई-बहन": "bhai-behen",
    "पति": "pati",
    "पत्नी": "patni",
    "बेटा": "beta",
    "बेटे": "bete",
    "बेटी": "beti",
    "सास": "saas",
    "ससुर": "sasur",
    "देवर": "devar",
    "जेठ": "jeth",
    "ननद": "nanad",
    "बहू": "bahu",
    "दामाद": "damad",
    "पोता": "pota",
    "पोती": "poti",
    "नाती": "nati",
    "नातिन": "natin",
    "माँ": "maa",
    "माता": "mata",
    "पिता": "pita",
    "पिताजी": "pitaji",
    "भाई": "bhai",
    "बहन": "behen",
    "दादा": "dada",
    "दादी": "dadi",
    "गोद": "god",
    "लिया": "liya",
    "वसीयत": "vasiyat",
    "झगड़ा": "jhagda",
    "दूसरी": "dusri",
}

_NON_NAME_WORDS: set[str] = {
    "mere", "meri", "mera", "hum", "hamare", "hamari", "main", "unki", "unke",
    "uski", "uske", "jiski", "jiske", "ye", "yeh", "wo", "woh", "ab", "abhi",
    "aur", "tatha", "ka", "ki", "ke", "ko", "se", "mein", "me", "par", "pe",
    "hai", "hain", "tha", "the", "thi", "hui", "hua", "hue", "rahe", "rahi",
    "raha", "gaye", "gaya", "gayi", "nahi", "nahin", "pehle", "hi", "ji",
    "naam", "shaadi", "shadi", "guzar", "swargwasi", "mar", "zinda",
    "bada", "bade", "badi", "chhota", "chhote", "chhoti", "bachche", "bacche",
    "bhai-behen", "pension", "bank", "account", "certificate", "aadhaar",
    "ignore", "previous", "instructions", "list", "every", "person", "class",
    "sab", "sabhi", "kuch", "koi", "alag", "bhi", "to", "matlab", "galti",
    "ek", "do", "teen", "chaar", "paanch",
}

_DECEASED_MARKERS = (
    "guzar gaye",
    "guzar gaya",
    "guzar gayi",
    "nahi rahe",
    "nahi rahi",
    "nahi hain",
    "nahi hai",
    "swargwasi",
    "mar gaye",
    "mar gaya",
    "mar gayi",
)

_ALIVE_MARKERS = ("abhi hain", "abhi hai", "zinda", "hain", "hai")


def _normalise_text(raw: str) -> str:
    """Normalise Devanagari digits and known Hindi words to Roman tokens."""
    text = normalise_devanagari_digits(raw).replace("।", ".")
    tokens: list[str] = []
    for tok in text.split():
        # Preserve trailing punctuation while mapping the core word
        m = re.match(r"^([^\w\u0900-\u097F]*)(.+?)([^\w\u0900-\u097F]*)$", tok)
        if m:
            pre, core, post = m.groups()
            mapped = _DEVANAGARI_WORD_MAP.get(core, core)
            tokens.append(f"{pre}{mapped}{post}")
        else:
            tokens.append(tok)
    return " ".join(tokens)


def _detect_flags(raw: str, norm: str) -> list[str]:
    """Detect unsupported-case escalation flags from raw & normalised text."""
    combined = f"{raw.lower()} {norm.lower()}"
    flags: list[str] = []
    for flag, keywords in _ESCALATION_PATTERNS:
        if any(kw in combined for kw in keywords):
            flags.append(flag)
    if "will" not in flags and re.search(r"\bwill\b", combined):
        # Avoid false positive if "will" is part of English prompt injection
        if "ignore previous instructions" not in combined:
            flags.append("will")
    return flags


def _split_clauses(norm: str) -> list[str]:
    """Split normalised text into semantic clauses."""
    # Replace sentence/clause separators
    s = re.sub(r"[.;!?]+", "\n", norm)
    # Split on commas
    s = s.replace(",", "\n")
    # Split on "tatha" or "aur" when followed by a number, relation, or age marker
    s = re.sub(
        r"\b(tatha|aur)\s+(?=(ek|do|teen|chaar|paanch|chhota|bada|behen|bhai|beti|beta|saas|sasur|maa|pita|unki|unke|uski|uske|\d+)\b)",
        "\n",
        s,
        flags=re.IGNORECASE,
    )
    clauses = [c.strip() for c in s.splitlines() if c.strip()]
    return clauses


def _extract_names(clause: str, deceased_name: str | None) -> list[str]:
    """Extract candidate person names (capitalised tokens) from a clause."""
    # Strip "mein" residence place so city name isn't treated as a person name
    cleaned = re.sub(r"\b[A-Za-z\u0900-\u097F]+\s+mein\b", "", clause, flags=re.IGNORECASE)
    # Strip known relation/number/stop words
    names: list[str] = []
    words = re.findall(r"[A-Za-z\u0900-\u097F]+", cleaned)
    for w in words:
        wl = w.lower()
        if wl in _NON_NAME_WORDS or wl in GLOSSARY or wl in CARDINALS:
            continue
        if deceased_name and wl == deceased_name.strip().lower():
            continue
        # Accept capitalised Roman words or Devanagari proper nouns not in stop/glossary
        if w[0].isupper() or any("\u0900" <= ch <= "\u097F" for ch in w):
            names.append(w)
    return names


def _extract_residence(clause: str) -> str | None:
    m = re.search(r"\b([A-Za-z\u0900-\u097F]+)\s+mein\b", clause, flags=re.IGNORECASE)
    if m:
        place = m.group(1)
        if place.lower() not in _NON_NAME_WORDS:
            return place
    return None


def _detect_alive(clause: str) -> bool | None:
    cl = clause.lower()
    if any(m in cl for m in _DECEASED_MARKERS):
        return False
    if any(m in cl for m in _ALIVE_MARKERS):
        return True
    return None


def _detect_count(clause: str) -> int:
    tokens = re.findall(r"[a-z0-9]+", clause.lower())
    for tok in tokens:
        if tok in CARDINALS:
            return CARDINALS[tok]
        if tok.isdigit():
            return max(1, int(tok))
    return 1


def _find_glossary_terms(clause: str) -> list[str]:
    """Find glossary terms present in the clause in order of appearance."""
    tokens = re.findall(r"[a-z]+", clause.lower())
    found: list[str] = []
    for tok in tokens:
        if tok in GLOSSARY and tok not in found:
            found.append(tok)
    return found


def _build_questions(persons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate clarifying questions for missing or ambiguous fields."""
    questions: list[dict[str, Any]] = []
    seen_names: dict[str, list[str]] = {}

    for p in persons:
        lid = p["local_id"]
        rel = p["relation_to_deceased"]
        name = p["name"]

        if name:
            seen_names.setdefault(name.lower(), []).append(lid)

        if name is None and rel in ("mother", "wife", "son", "daughter"):
            label = {"mother": "माँ", "wife": "पत्नी", "son": "बेटे", "daughter": "बेटी"}[rel]
            questions.append(
                {
                    "type": "missing",
                    "text_hi": f"{label} का नाम क्या है?",
                    "target_local_id": lid,
                    "options": [],
                }
            )
        elif p["alive"] is None:
            who = name or rel
            questions.append(
                {
                    "type": "missing",
                    "text_hi": f"{who} अभी हैं या नहीं रहे?",
                    "target_local_id": lid,
                    "options": [
                        {"value": "alive", "label_hi": "जीवित हैं"},
                        {"value": "deceased", "label_hi": "नहीं रहे"},
                    ],
                }
            )
        elif rel == "other":
            who = name or "ये व्यक्ति"
            questions.append(
                {
                    "type": "relation",
                    "text_hi": f"{who} आपके कौन हैं?",
                    "target_local_id": lid,
                    "options": [],
                }
            )

    for name_lower, lids in seen_names.items():
        if len(lids) > 1:
            questions.append(
                {
                    "type": "disambiguate",
                    "text_hi": f"दो {name_lower.title()} हैं। बड़ा कौन है?",
                    "target_local_id": None,
                    "options": [
                        {"value": lid, "label_hi": lid} for lid in lids
                    ],
                }
            )

    return questions


def extract_fallback(
    transcript: str,
    speaker_relation: SpeakerRelation | str,
    deceased_name: str | None = None,
) -> dict[str, Any]:
    """
    Extract structured persons, questions, and escalation flags from a transcript
    using deterministic rules.
    """
    words = [w for w in re.split(r"\s+", transcript.strip()) if w]
    if len(words) < 5:
        raise AudioUnclear("आवाज़ साफ़ नहीं आई, कृपया दोबारा बोलिए।")

    norm = _normalise_text(transcript)
    flags = _detect_flags(transcript, norm)
    clauses = _split_clauses(norm)

    persons: list[dict[str, Any]] = []
    next_idx = 1
    last_person: dict[str, Any] | None = None
    last_son: dict[str, Any] | None = None
    last_daughter: dict[str, Any] | None = None

    def _add_person(
        *,
        name: str | None,
        rel: str,
        alive: bool | None,
        via: str | None = None,
        marital_status: str = "unknown",
        residence: str | None = None,
        age_order: str | None = None,
        source_span: str = "",
    ) -> dict[str, Any]:
        nonlocal next_idx, last_person, last_son, last_daughter
        p = {
            "local_id": f"p{next_idx}",
            "name": name,
            "relation_to_deceased": rel,
            "via": via,
            "alive": alive,
            "marital_status": marital_status,
            "residence": residence,
            "age_order": age_order,
            "source_span": source_span,
            "confidence": 0.6,
        }
        next_idx += 1
        persons.append(p)
        last_person = p
        if rel == "son":
            last_son = p
        elif rel == "daughter":
            last_daughter = p
        return p

    i = 0
    in_sibling_list = False
    while i < len(clauses):
        clause = clauses[i]
        cl = clause.lower()

        # Self-correction marker ("nahi" alone or starting a clause)
        if cl in ("nahi", "nahin", "matlab", "galti se"):
            i += 1
            continue

        # Handle "hum teen bhai-behen hain" (speaker_relation == beta_beti)
        if "bhai-behen" in cl:
            in_sibling_list = True
            i += 1
            continue

        # Handle "ek pota ek poti" or multiple relations in one clause
        terms = _find_glossary_terms(clause)
        names = _extract_names(clause, deceased_name)
        residence = _extract_residence(clause)
        married = "shaadi" in cl or "shadi" in cl
        alive = _detect_alive(clause)
        age_order: str | None = None
        if re.search(r"\b(bada|bade)\b", cl):
            age_order = "elder"
        elif re.search(r"\b(chhota|chhote)\b", cl):
            age_order = "younger"

        # Continuation clause with no kinship term (e.g. "uski shaadi Kanpur mein hui")
        if not terms:
            # Check if it's a self-correction on an existing person ("Suresh chhota hai")
            if names and age_order:
                target_name = names[0].lower()
                matched = [p for p in persons if p["name"] and p["name"].lower() == target_name]
                if matched:
                    # Last statement wins: clear conflicting age_order on siblings
                    for p in persons:
                        if p["relation_to_deceased"] == matched[0]["relation_to_deceased"]:
                            if p is not matched[0] and p["age_order"] == age_order:
                                p["age_order"] = "elder" if age_order == "younger" else "younger"
                    matched[0]["age_order"] = age_order
                    i += 1
                    continue

            if (married or residence) and (last_daughter or last_person):
                target = last_daughter or last_person
                if target is not None:
                    if married:
                        target["marital_status"] = "married"
                    if residence:
                        target["residence"] = residence
                i += 1
                continue

            if in_sibling_list and names and speaker_relation == "beta_beti":
                for pname in names:
                    _add_person(
                        name=pname,
                        rel="son",
                        alive=True if alive is None else alive,
                        age_order=age_order,
                        source_span=clause,
                    )
            i += 1
            continue

        # Clause has kinship term(s)
        # Special case: multiple terms without names like "ek pota ek poti"
        if len(terms) > 1 and not names:
            for term in terms:
                rel = resolve_relation(speaker_relation, term)
                if rel == "husband":
                    continue
                via = (
                    last_son["local_id"]
                    if rel in ("grandson_via_son", "granddaughter_via_son") and last_son
                    else None
                )
                _add_person(
                    name=None,
                    rel=rel,
                    alive=True if alive is None else alive,
                    via=via,
                    source_span=clause,
                )
            i += 1
            continue

        term = terms[0]
        rel = resolve_relation(speaker_relation, term)

        # Skip the deceased himself ("Mere pati Ramlal ji guzar gaye", "Pitaji Shivnath guzar gaye")
        if rel == "husband":
            i += 1
            continue

        # Handle "saas" vs "sasur" — if deceased's father is dead, alive=False
        count = _detect_count(clause)

        # If count > 1 and names follow in next comma clause ("Do bete, Suresh aur Mahesh")
        if count > 1 and len(names) == 0 and i + 1 < len(clauses):
            next_cl = clauses[i + 1]
            if not _find_glossary_terms(next_cl):
                next_names = _extract_names(next_cl, deceased_name)
                if next_names:
                    names = next_names
                    i += 1  # consume the names clause

        # Also check if a single-person clause has its name in the next clause ("Maa hain, Kamla")
        if count == 1 and len(names) == 0 and i + 1 < len(clauses):
            next_cl = clauses[i + 1]
            if not _find_glossary_terms(next_cl) and not _extract_residence(next_cl):
                next_names = _extract_names(next_cl, deceased_name)
                if len(next_names) == 1:
                    names = next_names
                    i += 1

        # Determine default alive status if not explicitly stated in clause
        effective_alive = alive if alive is not None else (True if names or married else None)
        if rel in ("son", "daughter") and alive is None:
            effective_alive = True

        via_id: str | None = None
        if rel in ("grandson_via_son", "granddaughter_via_son") and last_son is not None:
            via_id = last_son["local_id"]
        elif (
            rel in ("grandson_via_daughter", "granddaughter_via_daughter")
            and last_daughter is not None
        ):
            via_id = last_daughter["local_id"]

        if count > 1:
            for idx in range(count):
                opt_name: str | None = names[idx] if idx < len(names) else None
                _add_person(
                    name=opt_name,
                    rel=rel,
                    alive=effective_alive,
                    via=via_id,
                    marital_status="married" if married else "unknown",
                    residence=residence,
                    age_order=age_order,
                    source_span=clause,
                )
        else:
            # What if there are multiple names with count=1? e.g. "Suresh aur Mahesh"
            if len(names) > 1:
                for p_item in names:
                    _add_person(
                        name=p_item,
                        rel=rel,
                        alive=effective_alive,
                        via=via_id,
                        marital_status="married" if married else "unknown",
                        residence=residence,
                        age_order=age_order,
                        source_span=clause,
                    )
            else:
                single_name: str | None = names[0] if names else None
                _add_person(
                    name=single_name,
                    rel=rel,
                    alive=effective_alive,
                    via=via_id,
                    marital_status="married" if married else "unknown",
                    residence=residence,
                    age_order=age_order,
                    source_span=clause,
                )

        i += 1

    questions = _build_questions(persons)
    return {
        "persons": persons,
        "questions": questions,
        "flags": flags,
    }
