"""
Core domain types matching DATABASE.md and API_SPEC.md.
Pure Python dataclasses — no DB or web framework dependencies.
"""

from dataclasses import dataclass
from typing import Literal

SpeakerRelation = Literal["patni", "beta_beti", "anya"]

RelationToDeceased = Literal[
    "wife",
    "husband",
    "son",
    "daughter",
    "mother",
    "father",
    "brother",
    "sister",
    "grandson_via_son",
    "granddaughter_via_son",
    "grandson_via_daughter",
    "granddaughter_via_daughter",
    "daughter_in_law_widow",
    "son_in_law",
    "other",
]

MaritalStatus = Literal["married", "unmarried", "widowed", "unknown"]
AgeOrder = Literal["elder", "younger"]
HeirClass = Literal["I", "II", "OTHER", "NOT_APPLICABLE", "UNKNOWN"]


@dataclass
class Person:
    """Domain representation of a family member (matches DATABASE.md persons table)."""

    local_id: str
    relation_to_deceased: RelationToDeceased | str
    name: str | None = None
    via_person_id: str | None = None
    alive: bool | None = None
    marital_status: MaritalStatus = "unknown"
    residence: str | None = None
    age_order: AgeOrder | None = None
    confidence: float = 1.0
    heir_class: HeirClass | None = None
    heir_reason_hi: str | None = None
    flagged: bool = False
    operator_ack: bool = False
