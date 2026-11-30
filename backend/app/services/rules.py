"""
Deterministic Hindu Succession Act (Class I / Class II) rules engine.

Scope: Hindu, male deceased, intestate (no will).
The LLM NEVER decides inheritance — only this module does.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from app.services.domain import HeirClass, Person

_GRANDCHILD_RELATIONS = {
    "grandson_via_son",
    "granddaughter_via_son",
    "grandson_via_daughter",
    "granddaughter_via_daughter",
}


@dataclass(frozen=True)
class Classification:
    """Classification result for one person."""

    person_id: str
    heir_class: HeirClass
    reason_hi: str
    reason_en: str


def _classify_one(person: Person, by_id: dict[str, Person]) -> Classification:
    """Classify a single person according to BACKEND.md §6."""
    pid = person.local_id
    rel = person.relation_to_deceased

    if person.alive is None:
        return Classification(
            person_id=pid,
            heir_class="UNKNOWN",
            reason_hi="जीवित होने की जानकारी नहीं है",
            reason_en="Alive status unknown; question needed",
        )

    if person.alive is False:
        return Classification(
            person_id=pid,
            heir_class="NOT_APPLICABLE",
            reason_hi="देहांत हो चुका है",
            reason_en="Deceased",
        )

    # Alive is True from here onward
    if rel == "wife":
        return Classification(
            person_id=pid,
            heir_class="I",
            reason_hi="पत्नी (विधवा) — पहली श्रेणी की वारिस",
            reason_en="Widow — Class I heir",
        )
    if rel == "son":
        return Classification(
            person_id=pid,
            heir_class="I",
            reason_hi="बेटा — पहली श्रेणी का वारिस",
            reason_en="Son — Class I heir",
        )
    if rel == "daughter":
        return Classification(
            person_id=pid,
            heir_class="I",
            reason_hi="बेटी — पहली श्रेणी की वारिस",
            reason_en="Daughter — Class I heir",
        )
    if rel == "mother":
        return Classification(
            person_id=pid,
            heir_class="I",
            reason_hi="माँ — पहली श्रेणी की वारिस",
            reason_en="Mother — Class I heir",
        )

    if rel in _GRANDCHILD_RELATIONS:
        if person.via_person_id is None:
            return Classification(
                person_id=pid,
                heir_class="UNKNOWN",
                reason_hi="माता/पिता की जानकारी स्पष्ट नहीं है",
                reason_en="Parent link (via) missing; question needed",
            )
        parent = by_id.get(person.via_person_id)
        if parent is None or parent.alive is None:
            return Classification(
                person_id=pid,
                heir_class="UNKNOWN",
                reason_hi="माता/पिता जीवित हैं या नहीं, यह स्पष्ट नहीं है",
                reason_en="Parent alive status unknown; question needed",
            )
        if parent.alive is False:
            return Classification(
                person_id=pid,
                heir_class="I",
                reason_hi="पूर्व-मृत संतान के बच्चे — पहली श्रेणी के वारिस",
                reason_en="Child of predeceased son/daughter — Class I heir",
            )
        return Classification(
            person_id=pid,
            heir_class="OTHER",
            reason_hi="माता/पिता जीवित हैं, इसलिए पहली श्रेणी में नहीं",
            reason_en="Parent is alive; not a Class I heir",
        )

    if rel == "daughter_in_law_widow":
        if person.via_person_id is not None:
            husband = by_id.get(person.via_person_id)
            if husband is not None and husband.alive is True:
                return Classification(
                    person_id=pid,
                    heir_class="OTHER",
                    reason_hi="पति जीवित हैं, इसलिए पहली श्रेणी में नहीं",
                    reason_en="Husband is alive; not a widow of predeceased son",
                )
            if husband is not None and husband.alive is None:
                return Classification(
                    person_id=pid,
                    heir_class="UNKNOWN",
                    reason_hi="पति जीवित हैं या नहीं, यह स्पष्ट नहीं है",
                    reason_en="Predeceased son status unknown",
                )
        return Classification(
            person_id=pid,
            heir_class="I",
            reason_hi="पूर्व-मृत बेटे की विधवा — पहली श्रेणी की वारिस",
            reason_en="Widow of predeceased son — Class I heir",
        )

    if rel == "father":
        return Classification(
            person_id=pid,
            heir_class="II",
            reason_hi="पिता — दूसरी श्रेणी (पहली श्रेणी के वारिस न होने पर ही मान्य)",
            reason_en="Father — Class II (only if no Class I heir)",
        )
    if rel in ("brother", "sister"):
        label = "भाई" if rel == "brother" else "बहन"
        label_en = "Brother" if rel == "brother" else "Sister"
        return Classification(
            person_id=pid,
            heir_class="II",
            reason_hi=f"{label} — दूसरी श्रेणी (पहली श्रेणी के वारिस न होने पर ही मान्य)",
            reason_en=f"{label_en} — Class II (only if no Class I heir)",
        )

    return Classification(
        person_id=pid,
        heir_class="OTHER",
        reason_hi="पहली श्रेणी में नहीं, ऑपरेटर से जाँच करवाएँ",
        reason_en="Not Class I, check with operator",
    )


def classify(persons: list[Person]) -> list[Classification]:
    """Classify every person deterministically under the Hindu Succession Act."""
    by_id = {p.local_id: p for p in persons}
    return [_classify_one(p, by_id) for p in persons]


def class_ii_applicable(classifications: list[Classification]) -> bool:
    """Return True only when there are no Class I heirs."""
    return not any(c.heir_class == "I" for c in classifications)


def indicative_shares(persons: list[Person]) -> dict[str, Fraction]:
    """
    Compute indicative Class I shares under Section 10 of the Hindu Succession Act.

    Rules:
    - Living widow(s) together take 1 share.
    - Each living son, daughter, and mother takes 1 share each.
    - Each predeceased son or daughter with living Class I descendants
      (children or widow of predeceased son) takes 1 branch share, divided
      equally among those living Class I descendants.

    Returns a mapping {local_id: Fraction}. Returns empty dict if no Class I heirs.
    """
    classifications = classify(persons)
    class_i_ids = {c.person_id for c in classifications if c.heir_class == "I"}
    if not class_i_ids:
        return {}

    by_id = {p.local_id: p for p in persons}
    class_i_persons = [p for p in persons if p.local_id in class_i_ids]

    widows = [p for p in class_i_persons if p.relation_to_deceased == "wife"]
    direct_heirs = [
        p
        for p in class_i_persons
        if p.relation_to_deceased in ("son", "daughter", "mother")
    ]
    descendant_heirs = [
        p
        for p in class_i_persons
        if p.relation_to_deceased in _GRANDCHILD_RELATIONS
        or p.relation_to_deceased == "daughter_in_law_widow"
    ]

    # Group branch heirs by their predeceased parent's local_id
    branches: dict[str, list[Person]] = {}
    for p in descendant_heirs:
        branch_key = p.via_person_id or f"_unlinked_{p.local_id}"
        branches.setdefault(branch_key, []).append(p)

    # Filter out any branch whose parent is not actually a person if unlinked?
    # Keep all branches with at least one Class I descendant.
    total_units = (
        (1 if widows else 0)
        + len(direct_heirs)
        + len(branches)
    )
    if total_units == 0:
        return {}

    shares: dict[str, Fraction] = {}
    if widows:
        widow_share = Fraction(1, total_units * len(widows))
        for w in widows:
            shares[w.local_id] = widow_share

    unit = Fraction(1, total_units)
    for p in direct_heirs:
        shares[p.local_id] = unit

    for branch_key, members in branches.items():
        _ = by_id.get(branch_key)  # branch represents 1 share divided among members
        member_share = Fraction(1, total_units * len(members))
        for m in members:
            shares[m.local_id] = member_share

    return shares
