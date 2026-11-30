"""
Kinship glossary and speaker-relative relation resolution.

Maps spoken Hindi/Bhojpuri/Awadhi/Hinglish terms (Devanagari & Roman)
to a relation from the speaker's point of view, then resolves
(speaker_relation, term) -> relation_to_deceased.

Unknown pairs always return "other" — never a guess.
"""

from app.services.domain import SpeakerRelation

# Spoken term (lowercase Roman or Devanagari) -> relation_to_speaker
GLOSSARY: dict[str, str] = {
    # Husband
    "pati": "husband",
    "husband": "husband",
    "malik": "husband",
    "swami": "husband",
    "shauhar": "husband",
    "पति": "husband",
    "मालिक": "husband",
    # Wife
    "patni": "wife",
    "biwi": "wife",
    "wife": "wife",
    "patni ji": "wife",
    "पत्नी": "wife",
    "बीवी": "wife",
    # Son
    "beta": "son",
    "bete": "son",
    "beton": "son",
    "ladka": "son",
    "lalla": "son",
    "putra": "son",
    "son": "son",
    "बेटा": "son",
    "बेटे": "son",
    "बेटों": "son",
    "लड़का": "son",
    "लल्ला": "son",
    "पुत्र": "son",
    # Daughter
    "beti": "daughter",
    "betiyan": "daughter",
    "betiyon": "daughter",
    "ladki": "daughter",
    "putri": "daughter",
    "daughter": "daughter",
    "बेटी": "daughter",
    "बेटियाँ": "daughter",
    "लड़की": "daughter",
    "पुत्री": "daughter",
    # Mother-in-law / Father-in-law
    "saas": "mother_in_law",
    "सास": "mother_in_law",
    "sasur": "father_in_law",
    "ससुर": "father_in_law",
    # Husband's brothers & their wives
    "devar": "husband_younger_brother",
    "देवर": "husband_younger_brother",
    "jeth": "husband_elder_brother",
    "जेठ": "husband_elder_brother",
    "jethani": "jeth_wife",
    "जेठानी": "jeth_wife",
    "devrani": "devar_wife",
    "देवरानी": "devar_wife",
    # Husband's sister & her husband
    "nanad": "husband_sister",
    "ननद": "husband_sister",
    "nandoi": "nanad_husband",
    "ननदोई": "nanad_husband",
    # In-laws (children's spouses)
    "bahu": "daughter_in_law",
    "putohu": "daughter_in_law",
    "patohu": "daughter_in_law",
    "बहू": "daughter_in_law",
    "पतोहू": "daughter_in_law",
    "damad": "son_in_law",
    "दामाद": "son_in_law",
    # Grandchildren
    "pota": "grandson_via_son",
    "pote": "grandson_via_son",
    "पोता": "grandson_via_son",
    "पोते": "grandson_via_son",
    "poti": "granddaughter_via_son",
    "पोती": "granddaughter_via_son",
    "nati": "grandson_via_daughter",
    "naati": "grandson_via_daughter",
    "नाती": "grandson_via_daughter",
    "natin": "granddaughter_via_daughter",
    "naatin": "granddaughter_via_daughter",
    "नातिन": "granddaughter_via_daughter",
    # Nephew / Niece
    "bhatija": "brother_son",
    "भतीजा": "brother_son",
    "bhatiji": "brother_daughter",
    "भतीजी": "brother_daughter",
    # Mother
    "maa": "mother",
    "ma": "mother",
    "amma": "mother",
    "mata": "mother",
    "mata ji": "mother",
    "mataji": "mother",
    "mother": "mother",
    "माँ": "mother",
    "माता": "mother",
    "माताजी": "mother",
    "अम्मा": "mother",
    # Father
    "pita": "father",
    "pitaji": "father",
    "pita ji": "father",
    "babuji": "father",
    "bapu": "father",
    "papa": "father",
    "father": "father",
    "पिता": "father",
    "पिताजी": "father",
    "बाबूजी": "father",
    "बापू": "father",
    # Grandparents (paternal & maternal)
    "dada": "paternal_grandfather",
    "dadaji": "paternal_grandfather",
    "दादा": "paternal_grandfather",
    "दादाजी": "paternal_grandfather",
    "dadi": "paternal_grandmother",
    "dadiji": "paternal_grandmother",
    "दादी": "paternal_grandmother",
    "दादीजी": "paternal_grandmother",
    "nana": "maternal_grandfather",
    "नाना": "maternal_grandfather",
    "nani": "maternal_grandmother",
    "नानी": "maternal_grandmother",
    # Siblings
    "bhai": "brother",
    "bhaiya": "brother",
    "brother": "brother",
    "भाई": "brother",
    "भैया": "brother",
    "behen": "sister",
    "bahan": "sister",
    "behna": "sister",
    "didi": "sister",
    "sister": "sister",
    "बहन": "sister",
    "दीदी": "sister",
}

# (speaker_relation, relation_to_speaker) -> relation_to_deceased
_SPEAKER_TO_DECEASED: dict[tuple[str, str], str] = {
    # ---- Speaker: Widow (patni) ----
    ("patni", "husband"): "husband",  # the deceased himself
    ("patni", "mother_in_law"): "mother",
    ("patni", "father_in_law"): "father",
    ("patni", "husband_younger_brother"): "brother",
    ("patni", "husband_elder_brother"): "brother",
    ("patni", "husband_sister"): "sister",
    ("patni", "son"): "son",
    ("patni", "daughter"): "daughter",
    ("patni", "daughter_in_law"): "daughter_in_law_widow",
    ("patni", "son_in_law"): "son_in_law",
    ("patni", "grandson_via_son"): "grandson_via_son",
    ("patni", "granddaughter_via_son"): "granddaughter_via_son",
    ("patni", "grandson_via_daughter"): "grandson_via_daughter",
    ("patni", "granddaughter_via_daughter"): "granddaughter_via_daughter",
    ("patni", "brother_son"): "other",
    ("patni", "brother_daughter"): "other",
    # ---- Speaker: Son / Daughter (beta_beti) ----
    ("beta_beti", "father"): "husband",  # the deceased himself
    ("beta_beti", "mother"): "wife",  # speaker's mother = deceased's wife
    ("beta_beti", "paternal_grandfather"): "father",
    ("beta_beti", "paternal_grandmother"): "mother",
    ("beta_beti", "brother"): "son",  # speaker's brother = deceased's son
    ("beta_beti", "sister"): "daughter",  # speaker's sister = deceased's daughter
    ("beta_beti", "maternal_grandfather"): "other",
    ("beta_beti", "maternal_grandmother"): "other",
    # ---- Speaker: Other (anya) ----
    ("anya", "wife"): "wife",
    ("anya", "husband"): "husband",
    ("anya", "son"): "son",
    ("anya", "daughter"): "daughter",
    ("anya", "mother"): "mother",
    ("anya", "father"): "father",
    ("anya", "brother"): "brother",
    ("anya", "sister"): "sister",
    ("anya", "grandson_via_son"): "grandson_via_son",
    ("anya", "granddaughter_via_son"): "granddaughter_via_son",
    ("anya", "grandson_via_daughter"): "grandson_via_daughter",
    ("anya", "granddaughter_via_daughter"): "granddaughter_via_daughter",
    ("anya", "daughter_in_law"): "daughter_in_law_widow",
    ("anya", "son_in_law"): "son_in_law",
}

RELATION_LABELS_HI: dict[str, str] = {
    "wife": "पत्नी",
    "husband": "पति (मृतक)",
    "son": "बेटा",
    "daughter": "बेटी",
    "mother": "माँ",
    "father": "पिता",
    "brother": "भाई",
    "sister": "बहन",
    "grandson_via_son": "पोता",
    "granddaughter_via_son": "पोती",
    "grandson_via_daughter": "नाती",
    "granddaughter_via_daughter": "नातिन",
    "daughter_in_law_widow": "पुत्रवधू (विधवा)",
    "son_in_law": "दामाद",
    "other": "अन्य",
}


def lookup_speaker_term(term: str) -> str | None:
    """Normalise a spoken kinship term to a relation_to_speaker key, or None if unknown."""
    cleaned = " ".join(term.strip().lower().split())
    return GLOSSARY.get(cleaned)


def resolve_relation(speaker_relation: SpeakerRelation | str, term: str) -> str:
    """
    Resolve a spoken kinship term into relation_to_deceased given speaker_relation.
    Returns 'other' for any unknown term or unmapped (speaker, term) pair.
    """
    speaker_key = speaker_relation.strip().lower()
    rel_to_speaker = lookup_speaker_term(term)
    if rel_to_speaker is None:
        return "other"
    return _SPEAKER_TO_DECEASED.get((speaker_key, rel_to_speaker), "other")


def relation_label_hi(relation_to_deceased: str) -> str:
    """Return the Hindi display label for a canonical relation_to_deceased."""
    return RELATION_LABELS_HI.get(relation_to_deceased, "अन्य")
