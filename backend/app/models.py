"""
SQLAlchemy 2 ORM models matching DATABASE.md §2 DDL.
Tables: cases, persons, utterances, questions, change_log.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    deceased_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    speaker_relation: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="CREATED")
    scope_religion: Mapped[str] = mapped_column(String(20), nullable=False, default="hindu")
    scope_gender: Mapped[str] = mapped_column(String(20), nullable=False, default="male")
    flags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provider: Mapped[str] = mapped_column(String(20), nullable=False, default="fallback")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)
    expires_at: Mapped[str] = mapped_column(String(40), nullable=False)

    persons: Mapped[list[PersonRow]] = relationship(
        back_populates="case", cascade="all, delete-orphan", order_by="PersonRow.local_id"
    )
    utterances: Mapped[list[Utterance]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    questions: Mapped[list[QuestionRow]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    change_logs: Mapped[list[ChangeLog]] = relationship(
        back_populates="case", cascade="all, delete-orphan", order_by="ChangeLog.created_at"
    )

    __table_args__ = (Index("idx_cases_expires", "expires_at"),)


class PersonRow(Base):
    __tablename__ = "persons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False
    )
    local_id: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    relation_to_deceased: Mapped[str] = mapped_column(String(40), nullable=False)
    via_person_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("persons.id", ondelete="SET NULL"), nullable=True
    )
    alive: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    marital_status: Mapped[str] = mapped_column(String(20), nullable=False, default="unknown")
    residence: Mapped[str | None] = mapped_column(String(80), nullable=True)
    age_order: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    heir_class: Mapped[str | None] = mapped_column(String(20), nullable=True)
    heir_reason_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    flagged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    operator_ack: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)

    case: Mapped[Case] = relationship(back_populates="persons")

    __table_args__ = (
        UniqueConstraint("case_id", "local_id", name="uq_persons_case_local"),
        Index("idx_persons_case", "case_id"),
    )


class Utterance(Base):
    __tablename__ = "utterances"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    stt_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)

    case: Mapped[Case] = relationship(back_populates="utterances")

    __table_args__ = (Index("idx_utterances_case", "case_id"),)


class QuestionRow(Base):
    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    text_hi: Mapped[str] = mapped_column(Text, nullable=False)
    target_person_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("persons.id", ondelete="SET NULL"), nullable=True
    )
    options: Mapped[list[dict[str, str]]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)
    answered_at: Mapped[str | None] = mapped_column(String(40), nullable=True)

    case: Mapped[Case] = relationship(back_populates="questions")

    __table_args__ = (Index("idx_questions_case_status", "case_id", "status"),)


class ChangeLog(Base):
    __tablename__ = "change_log"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False
    )
    utterance_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("utterances.id", ondelete="SET NULL"), nullable=True
    )
    ops: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    before_snapshot: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=_utcnow_iso)

    case: Mapped[Case] = relationship(back_populates="change_logs")

    __table_args__ = (Index("idx_changelog_case", "case_id", "created_at"),)
