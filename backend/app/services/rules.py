"""Deterministic succession rules: who is a Class I heir.

SCOPE: Hindu, male deceased, no will (Hindu Succession Act, 1956 as amended).
The LLM and the fallback parser only EXTRACT people. This module alone decides
the class of each person, so the law stays auditable and unit-tested.

This is a preparation aid, not legal advice. Have a lawyer review the table
before any real-world use. Not handled: great-grandchildren, remarriage rules,
joint-family property, state amendments, Class II ranking between entries.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .domain import Person

CLASS_I_DIRECT = frozenset({"wife", "son", "daughter", "mother"})
GRANDCHILD = frozenset(
    {
        "grandson_via_son",
        "granddaughter_via_son",
        "grandson_via_daughter",
        "granddaughter_via_daughter",
        "grandchild_via_son",
        "grandchild_via_daughter",
    }
)
# People who count as Class I only when the child they hang off has died first.
PREDECEASED_BRANCH = GRANDCHILD | {"daughter_in_law_widow"}
CLASS_II = frozenset({"father", "brother", "sister"})


@dataclass(frozen=True)
class Classification:
    person_id: str
    heir_class: str  # I | II | OTHER | NOT_APPLICABLE | UNKNOWN
    reason_hi: str
    reason_en: str


def _c(p: Person, cls: str, hi: str, en: str) -> Classification:
    return Classification(p.local_id, cls, hi, en)


def _classify_one(p: Person, by_id: dict[str, Person]) -> Classification:
    rel = p.relation_to_deceased

    if p.alive is None:
        return _c(p, "UNKNOWN", "जीवित हैं या नहीं, यह पता नहीं", "Unknown whether alive")
    if p.alive is False:
        return _c(p, "NOT_APPLICABLE", "अब जीवित नहीं हैं", "Deceased")

    if rel in CLASS_I_DIRECT:
        reasons = {
            "wife": ("पत्नी - पहली श्रेणी की वारिस", "Widow - Class I heir"),
            "son": ("बेटा - पहली श्रेणी का वारिस", "Son - Class I heir"),
            "daughter": (
                "बेटी - पहली श्रेणी की वारिस; शादी से हक़ नहीं बदलता",
                "Daughter - Class I heir; marriage does not change this",
            ),
            "mother": ("माँ - पहली श्रेणी की वारिस", "Mother - Class I heir"),
        }
        return _c(p, "I", *reasons[rel])

    if rel in PREDECEASED_BRANCH:
        parent = by_id.get(p.via) if p.via else None
        if parent is None or parent.alive is None:
            return _c(
                p,
                "UNKNOWN",
                "किसके बच्चे/पत्नी हैं या वे जीवित हैं, यह पता नहीं",
                "Parent or spouse link unknown",
            )
        if parent.alive:
            return _c(
                p,
                "NOT_APPLICABLE",
                "माता/पिता या पति जीवित हैं, इसलिए सीधा हक़ नहीं",
                "Parent or husband is alive, so no direct claim",
            )
        return _c(
            p,
            "I",
            "पहले गुज़र चुके बेटे/बेटी की शाखा - पहली श्रेणी",
            "Branch of a predeceased son or daughter - Class I",
        )

    if rel in CLASS_II:
        return _c(
            p,
            "II",
            "दूसरी श्रेणी - तभी जब पहली श्रेणी का कोई वारिस न हो",
            "Class II - only if there is no Class I heir",
        )

    return _c(p, "OTHER", "पहली श्रेणी में नहीं - ऑपरेटर से पूछें", "Not Class I - check with operator")


def classify(persons: list[Person]) -> list[Classification]:
    """One Classification per person, in the same order."""
    by_id = {p.local_id: p for p in persons}
    return [_classify_one(p, by_id) for p in persons]


def class_ii_applicable(classifications: list[Classification]) -> bool:
    """Class II heirs count only when there is no Class I heir and nothing is unknown."""
    return not any(c.heir_class in ("I", "UNKNOWN") for c in classifications)


def indicative_shares(
    persons: list[Person], classifications: list[Classification] | None = None
) -> dict[str, Fraction] | None:
    """Illustrative Class I shares (Section 10 style). INDICATIVE ONLY.

    Widows together take one share; each surviving son, daughter and the mother
    take one share each; each predeceased son's or daughter's branch together
    takes one share, split equally inside the branch.

    Returns None when the answer would be unsafe to show: anything unknown,
    any flagged person, or no Class I heir at all.
    """
    cls = classifications if classifications is not None else classify(persons)
    if any(c.heir_class == "UNKNOWN" for c in cls) or any(p.flagged for p in persons):
        return None
    heirs = [p for p, c in zip(persons, cls) if c.heir_class == "I"]
    if not heirs:
        return None

    units: list[list[Person]] = []
    widows = [p for p in heirs if p.relation_to_deceased == "wife"]
    if widows:
        units.append(widows)
    units.extend([p] for p in heirs if p.relation_to_deceased in ("son", "daughter", "mother"))

    branches: dict[str, list[Person]] = {}
    for p in heirs:
        if p.relation_to_deceased in PREDECEASED_BRANCH and p.via:
            branches.setdefault(p.via, []).append(p)
    units.extend(branches.values())

    per_unit = Fraction(1, len(units))
    return {p.local_id: per_unit / len(unit) for unit in units for p in unit}
