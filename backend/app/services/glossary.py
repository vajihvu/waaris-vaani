"""Kinship vocabulary and speaker-relative resolution.

The key idea of the product: kinship words are relative to the SPEAKER.
"saas" from a widow is the deceased's mother; from a daughter-in-law it is
someone else. `resolve()` turns (speaker, word) into a relation to the deceased.

Every table is stored in "folded" form (see `fold`) so Devanagari and Roman
spellings, with or without nukta, hit the same entry.
"""
from __future__ import annotations

import unicodedata
from typing import NamedTuple


def fold(text: str) -> str:
    """Lowercase, drop the Devanagari nukta, normalise unicode."""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = decomposed.replace("़", "")
    return unicodedata.normalize("NFC", stripped).lower().strip()


def _table(spec: dict[str, tuple[str, ...]]) -> dict[str, str]:
    return {fold(s): key for key, surfaces in spec.items() for s in surfaces}


def _words(*surfaces: str) -> frozenset[str]:
    return frozenset(fold(s) for s in surfaces)


# --- kin terms as spoken -> concept ------------------------------------------
KIN = _table(
    {
        "husband": ("pati", "patidev", "husband", "पति", "पतिदेव"),
        "wife": ("patni", "biwi", "bibi", "wife", "पत्नी", "बीवी", "बिवी"),
        "son": ("beta", "bete", "beton", "ladka", "lalla", "son", "sons",
                "बेटा", "बेटे", "बेटों", "लड़का", "लड़के"),
        "daughter": ("beti", "betiyan", "betiyaan", "betiyon", "ladki", "daughter",
                     "बेटी", "बेटियाँ", "बेटियां", "बेटियों", "लड़की"),
        "mother": ("maa", "maan", "mata", "mataji", "amma", "mummy", "mother",
                   "माँ", "मां", "माता", "माताजी", "अम्मा", "मम्मी"),
        "father": ("pita", "pitaji", "papa", "babuji", "baba", "bapu", "father",
                   "पिता", "पिताजी", "पापा", "बाबूजी", "बाबा", "बापू"),
        "saas": ("saas", "sas", "सास"),
        "sasur": ("sasur", "sasurji", "ससुर"),
        "devar": ("devar", "dewar", "देवर"),
        "jeth": ("jeth", "जेठ"),
        "nanad": ("nanad", "nanand", "ननद"),
        "bahu": ("bahu", "bahuein", "बहू", "बहु"),
        "damad": ("damad", "दामाद"),
        "pota": ("pota", "pote", "पोता", "पोते"),
        "poti": ("poti", "potiyan", "पोती", "पोतियाँ"),
        "nati": ("nati", "naati", "नाती"),
        "natin": ("natin", "nathin", "नातिन"),
        "bhai": ("bhai", "bhaiya", "भाई", "भैया"),
        "behen": ("behen", "bahan", "bahen", "didi", "बहन", "दीदी"),
        "dada": ("dada", "dadaji", "दादा"),
        "dadi": ("dadi", "दादी"),
        "chacha": ("chacha", "chachaji", "tau", "tauji", "चाचा", "ताऊ"),
        "bua": ("bua", "phuphu", "बुआ", "फुफू"),
        "bachcha": ("bachcha", "bachche", "bachhe", "bachchon", "bachon",
                    "बच्चा", "बच्चे", "बच्चों"),
        "other_kin": ("devrani", "jethani", "bhabhi", "nandoi", "sala", "sali",
                      "mama", "mausi", "chachi", "tai", "bhatija", "bhatiji",
                      "bhanja", "bhanji", "nana", "nani",
                      "देवरानी", "जेठानी", "भाभी", "ननदोई", "साला", "साली", "मामा",
                      "मौसी", "चाची", "ताई", "भतीजा", "भतीजी", "भांजा", "भांजी",
                      "नाना", "नानी"),
    }
)

# Plural spellings: a plural with no number ("bete Suresh aur Mahesh") means
# "as many as are named".
PLURAL_FORMS = _words(
    "bete", "beton", "betiyan", "betiyaan", "betiyon", "bachche", "bachhe",
    "bachchon", "bachon", "pote", "potiyan", "bahuein", "sons",
    "बेटे", "बेटों", "बेटियाँ", "बेटियां", "बेटियों", "बच्चे", "बच्चों",
    "पोते", "पोतियाँ", "लड़के",
)

# --- other token classes -----------------------------------------------------
AGE = _table(
    {
        "elder": ("bada", "bade", "badi", "bara", "elder", "बड़ा", "बड़े", "बड़ी"),
        "younger": ("chhota", "chhote", "chhoti", "chota", "choti", "younger",
                    "youngest", "छोटा", "छोटे", "छोटी"),
    }
)

DEAD = _words(
    "guzar", "gujar", "guzaar", "swargwasi", "swargvasi", "mrit", "dehant",
    "nidhan", "expired", "गुज़र", "गुजर", "स्वर्गवासी", "मृत", "देहांत", "निधन",
)
ALIVE = _words(
    "hain", "hai", "hein", "he", "abhi", "zinda", "jinda", "jeevit", "maujood",
    "हैं", "है", "अभी", "ज़िंदा", "जिंदा", "जीवित", "मौजूद",
)
NEGATION = _words("nahi", "nahin", "nai", "नहीं", "नही")
RAHE = _words("rahe", "rahi", "raha", "रहे", "रही", "रहा")  # "nahi rahe" = has passed
MARRIAGE = _words(
    "shaadi", "shadi", "vivah", "byah", "byahi", "shaadishuda",
    "शादी", "विवाह", "ब्याह", "ब्याही", "शादीशुदा",
)
IN_WORDS = _words("mein", "me", "में", "मे")
MAIN_WORDS = _words("main", "mai", "मैं")
AND_WORDS = _words("aur", "tatha", "और", "तथा")
SIBLING_SUMMARY = "bhaibehen"  # the parser rewrites "bhai-behen" to this token

DECEASED_POSSESSIVE = _words(
    "unki", "unke", "unka", "inki", "inke", "inka",
    "उनकी", "उनके", "उनका", "इनकी", "इनके", "इनका",
)

STOP = _words(
    # pronouns, postpositions, connectives
    "mere", "meri", "mera", "hamare", "hamari", "hamara", "ka", "ki", "ke", "ko",
    "se", "par", "per", "pe", "lekin", "magar", "toh", "to", "bhi", "hi", "ya",
    "wo", "woh", "vo", "ye", "yeh", "yah", "is", "us", "iske", "iski", "iska",
    "inke", "inki", "inka", "uske", "uski", "uska", "unke", "unki", "unka",
    "jiski", "jiske", "jiska", "jinki", "jinke", "jab", "tab", "ab", "pehle",
    "pahle", "baad", "phir", "fir", "bas", "sirf", "kuch", "sab", "sabhi",
    "saare", "sare", "hum", "ham", "hume", "humare", "aap", "tum", "ji", "jee",
    "shri", "shree", "sri", "smt", "shrimati", "ghar", "parivar", "family",
    "naam", "named", "log", "saath", "wahan", "yahan", "jo", "kaun", "kya",
    "kitne", "kitni", "dono",
    # verbs
    "gaye", "gaya", "gayi", "gae", "gai", "chuke", "chuki", "chuka", "tha",
    "thi", "the", "hua", "hue", "hui", "hota", "hoti", "hote", "rehte", "rehta",
    "rehti", "rahte", "rahta", "rahti", "chhod", "chhodkar", "chhode",
    # time words (dates of death)
    "saal", "mahine", "pichhle", "din",
    # Devanagari
    "मेरे", "मेरी", "मेरा", "हमारे", "हमारी", "का", "की", "के", "को", "से",
    "पर", "लेकिन", "तो", "भी", "ही", "या", "वो", "वह", "ये", "यह", "इस", "उस",
    "उसके", "उसकी", "उसका", "उनके", "उनकी", "उनका", "इसके", "इनके", "जिसकी",
    "जिसके", "जब", "तब", "अब", "पहले", "बाद", "फिर", "बस", "सिर्फ", "कुछ", "सब",
    "सभी", "हम", "आप", "तुम", "जी", "श्री", "श्रीमती", "घर", "परिवार", "नाम",
    "लोग", "साथ", "वहाँ", "वहां", "यहाँ", "यहां", "जो", "कौन", "क्या", "कितने",
    "गए", "गये", "गया", "गयी", "गई", "चुके", "चुकी", "था", "थी", "थे", "हुआ",
    "हुए", "हुई", "रहते", "रहता", "रहती", "छोड़", "छोड़कर", "साल", "महीने",
    "पिछले", "दिन", "दोनों",
)

# --- speaker-relative resolution --------------------------------------------


class Resolution(NamedTuple):
    relation: str  # a RELATIONS value, "self", or "child_of_owner"
    ask: bool      # True when the parser should ask "who is this?"


# Widow speaking ("patni"): words relative to HER.
_PATNI = {
    "husband": "self",            # the deceased himself
    "son": "son",
    "daughter": "daughter",
    "saas": "mother",             # her mother-in-law = deceased's mother
    "sasur": "father",
    "devar": "brother",
    "jeth": "brother",
    "nanad": "sister",
    "bahu": "daughter_in_law_widow",
    "damad": "son_in_law",
    "pota": "grandson_via_son",
    "poti": "granddaughter_via_son",
    "nati": "grandson_via_daughter",
    "natin": "granddaughter_via_daughter",
    "bachcha": "child_of_owner",  # needs "whose children": the parser decides
}

# Son/daughter speaking ("beta_beti"): words relative to THEM.
_CHILD = {
    "father": "self",
    "mother": "wife",             # their mother = deceased's wife
    "bhai": "son",
    "behen": "daughter",
    "dada": "father",
    "dadi": "mother",
    "chacha": "brother",
    "bua": "sister",
}


def resolve(speaker: str, concept: str, prev_norm: str | None = None) -> Resolution:
    """Relation to the deceased for a kin `concept` said by `speaker`.

    Unknown combinations return ("other", ask=True): never a guess.
    """
    if speaker == "patni":
        if concept in _PATNI:
            return Resolution(_PATNI[concept], False)
        if concept in ("mother", "father"):
            # Only "unki maa" (his mother) is safe; bare "maa" may be her own mother.
            if prev_norm in DECEASED_POSSESSIVE:
                return Resolution(concept, False)
        return Resolution("other", True)
    if speaker == "beta_beti":
        if concept in _CHILD:
            return Resolution(_CHILD[concept], False)
        return Resolution("other", True)
    return Resolution("other", True)


# (hindi, roman, hindi plural, roman plural)
LABELS: dict[str, tuple[str, str, str, str]] = {
    "wife": ("पत्नी", "patni", "पत्नियाँ", "patniyan"),
    "husband": ("पति", "pati", "पति", "pati"),
    "son": ("बेटा", "beta", "बेटे", "bete"),
    "daughter": ("बेटी", "beti", "बेटियाँ", "betiyan"),
    "mother": ("माँ", "maa", "माँ", "maa"),
    "father": ("पिता", "pita", "पिता", "pita"),
    "brother": ("भाई", "bhai", "भाई", "bhai"),
    "sister": ("बहन", "behen", "बहनें", "behenen"),
    "grandson_via_son": ("पोता", "pota", "पोते", "pote"),
    "granddaughter_via_son": ("पोती", "poti", "पोतियाँ", "potiyan"),
    "grandson_via_daughter": ("नाती", "nati", "नाती", "nati"),
    "granddaughter_via_daughter": ("नातिन", "natin", "नातिनें", "natinen"),
    "grandchild_via_son": ("पोता/पोती", "pota/poti", "बच्चे", "bachche"),
    "grandchild_via_daughter": ("नाती/नातिन", "nati/natin", "बच्चे", "bachche"),
    "daughter_in_law_widow": ("बहू", "bahu", "बहुएँ", "bahuen"),
    "son_in_law": ("दामाद", "damad", "दामाद", "damad"),
    "other": ("रिश्तेदार", "rishtedar", "रिश्तेदार", "rishtedar"),
}


def label(relation: str, *, plural: bool = False, roman: bool = False) -> str:
    hi, ro, hi_pl, ro_pl = LABELS.get(relation, LABELS["other"])
    if roman:
        return ro_pl if plural else ro
    return hi_pl if plural else hi


GLOSSARY = KIN


def resolve_relation(speaker: str, term: str) -> str:
    """Resolve a spoken kin term relative to speaker into a relation to deceased."""
    concept = KIN.get(fold(term))
    if concept is None:
        return "other"
    res = resolve(speaker, concept)
    return res.relation


def relation_label_hi(relation: str) -> str:
    """Return Hindi label for a canonical relation, or 'अन्य' for unknown."""
    if relation not in LABELS:
        return "अन्य"
    return LABELS[relation][0]
