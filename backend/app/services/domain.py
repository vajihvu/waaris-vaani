"""Core domain types matching DATABASE.md, API_SPEC.md, and Waaris Vaani core.

Pure Python dataclasses — no DB, web framework, or AI call dependencies.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

SPEAKER_RELATIONS = ("patni", "beta_beti", "anya")
SpeakerRelation = Literal["patni", "beta_beti", "anya"]

# Relations are always stated relative to the DECEASED, never the speaker.
# The two "grandchild_via_*" values are used when a narrator says "bachche"
# (children) without saying boy or girl.
RELATIONS = (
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
    "grandchild_via_son",
    "grandchild_via_daughter",
    "daughter_in_law_widow",
    "son_in_law",
    "other",
)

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
    "grandchild_via_son",
    "grandchild_via_daughter",
    "daughter_in_law_widow",
    "son_in_law",
    "other",
]

FLAGS = (
    "adopted",
    "second_marriage",
    "other_religion",
    "will",
    "dispute",
    "missing_person",
    "female_deceased",
)

HEIR_CLASSES = ("I", "II", "OTHER", "NOT_APPLICABLE", "UNKNOWN")

MaritalStatus = Literal["married", "unmarried", "widowed", "unknown"]
AgeOrder = Literal["elder", "younger"]
HeirClass = Literal["I", "II", "OTHER", "NOT_APPLICABLE", "UNKNOWN"]


class AudioUnclear(ValueError):
    """The transcript is too short or too poor to use. Nothing should be saved."""


@dataclass
class Person:
    """Domain representation of a family member (matches DATABASE.md persons table)."""

    local_id: str = ""
    relation_to_deceased: RelationToDeceased | str = "other"
    name: str | None = None
    via_person_id: str | None = None
    via: str | None = None  # alias for via_person_id (local_id of parent/spouse)
    alive: bool | None = None
    marital_status: MaritalStatus | str = "unknown"  # married | unmarried | widowed | unknown
    residence: str | None = None
    age_order: AgeOrder | str | None = None  # elder | younger | None
    confidence: float = 1.0
    heir_class: HeirClass | None = None
    heir_reason_hi: str | None = None
    flagged: bool = False
    operator_ack: bool = False

    def __post_init__(self) -> None:
        if self.via_person_id is None and self.via is not None:
            object.__setattr__(self, "via_person_id", self.via)
        elif self.via is None and self.via_person_id is not None:
            object.__setattr__(self, "via", self.via_person_id)

    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        # Only sync after __init__ has finished assigning all dataclass fields
        if "operator_ack" in self.__dict__:
            if name == "via" and getattr(self, "via_person_id", None) != value:
                super().__setattr__("via_person_id", value)
            elif name == "via_person_id" and getattr(self, "via", None) != value:
                super().__setattr__("via", value)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Question:
    type: str  # disambiguate | missing | confirm | relation
    text_hi: str
    text_roman: str = ""
    target_local_id: str | None = None
    options: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
