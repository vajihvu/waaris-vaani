"""
Pydantic v2 request/response models and application error exception.
Matches API_SPEC.md and AI_VOICE_DESIGN.md §3.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

SpeakerRelation = Literal["patni", "beta_beti", "anya"]
CaseStatus = Literal[
    "CREATED",
    "NARRATING",
    "EXTRACTED",
    "REVIEWING",
    "CONFIRMED",
    "DOCUMENTS_READY",
    "ESCALATED",
]
HeirClass = Literal["I", "II", "OTHER", "NOT_APPLICABLE", "UNKNOWN"]
TranscriptSource = Literal["browser_stt", "server_stt", "typed", "sample"]


class AppError(Exception):
    """Structured domain/HTTP error rendered in standard {error: {...}} format."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message_hi: str,
        message_en: str,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message_hi = message_hi
        self.message_en = message_en
        super().__init__(message_en)


# ---- Request schemas ---------------------------------------------------


class CreateCaseRequest(BaseModel):
    speaker_relation: SpeakerRelation
    deceased_name: str | None = Field(default=None, max_length=80)
    consent_given: bool


class CreateCaseResponse(BaseModel):
    id: str
    status: CaseStatus
    expires_at: str


class PostTranscriptRequest(BaseModel):
    text: str
    source: TranscriptSource
    stt_confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class PostCorrectionRequest(BaseModel):
    text: str = Field(max_length=1000)
    source: TranscriptSource
    expected_version: int = Field(ge=1)


class PostAnswerRequest(BaseModel):
    question_id: str
    answer: str = Field(max_length=200)
    source: TranscriptSource = "typed"


class ConfirmRequest(BaseModel):
    operator_ack_flagged: bool = False


# ---- Response schemas --------------------------------------------------


class PersonOut(BaseModel):
    local_id: str
    name: str | None = None
    relation_to_deceased: str
    relation_label_hi: str
    via: str | None = None
    alive: bool | None = None
    marital_status: Literal["married", "unmarried", "widowed", "unknown"] = "unknown"
    residence: str | None = None
    age_order: Literal["elder", "younger"] | None = None
    confidence: float
    flagged: bool
    operator_ack: bool = False
    heir_class: HeirClass
    heir_reason_hi: str


class QuestionOptionOut(BaseModel):
    value: str
    label_hi: str


class QuestionOut(BaseModel):
    id: str
    type: Literal["disambiguate", "missing", "confirm", "relation"]
    text_hi: str
    target: str | None = None
    options: list[QuestionOptionOut] = Field(default_factory=list)
    status: Literal["open", "answered", "dismissed"]


class TreeOut(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, str]]


class ReadbackOut(BaseModel):
    sentences_hi: list[str]
    sentences_roman: list[str]


class CaseStateOut(BaseModel):
    id: str
    status: CaseStatus
    deceased_name: str | None = None
    speaker_relation: SpeakerRelation
    flags: list[str] = Field(default_factory=list)
    persons: list[PersonOut] = Field(default_factory=list)
    questions: list[QuestionOut] = Field(default_factory=list)
    tree: TreeOut
    readback: ReadbackOut
    provider: str
    version: int
    expires_at: str


class ExtractionMetaOut(BaseModel):
    provider: str
    retried: bool
    latency_ms: int


class TranscriptResponseOut(CaseStateOut):
    extraction: ExtractionMetaOut
    notice: str | None = None
    referral_hi: str | None = None


class ClarificationOut(BaseModel):
    text_hi: str
    options: list[QuestionOptionOut] = Field(default_factory=list)


class CorrectionResponseOut(CaseStateOut):
    applied_ops: list[dict[str, Any]] = Field(default_factory=list)
    clarification: ClarificationOut | None = None


# ---- LLM output validation schema (AI_VOICE_DESIGN.md §3) --------------


class LLMPersonOut(BaseModel):
    local_id: str = Field(pattern=r"^p[0-9]+$")
    name: str | None = Field(default=None, max_length=80)
    relation_to_deceased: str
    via: str | None = None
    alive: bool | None = None
    marital_status: Literal["married", "unmarried", "widowed", "unknown"] = "unknown"
    residence: str | None = Field(default=None, max_length=80)
    age_order: Literal["elder", "younger"] | None = None
    source_span: str = ""
    confidence: float = Field(ge=0.0, le=1.0)


class LLMQuestionOut(BaseModel):
    type: Literal["disambiguate", "missing", "confirm", "relation"]
    text_hi: str
    target_local_id: str | None = None
    options: list[dict[str, str]] = Field(default_factory=list)


class LLMExtractionOutput(BaseModel):
    persons: list[LLMPersonOut]
    questions: list[LLMQuestionOut] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
