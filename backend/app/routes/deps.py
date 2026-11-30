"""Shared route helpers: case lookup, UUID validation, metrics counters."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models import Case
from app.routes.health import _COUNTERS
from app.schemas import AppError


def bump_metric(key: str, delta: int = 1) -> None:
    if key in _COUNTERS:
        _COUNTERS[key] += delta


def get_case_or_404(case_id: str, db: Session) -> Case:
    """Validate UUID format and fetch Case or raise 404 CASE_NOT_FOUND."""
    try:
        uuid.UUID(case_id)
    except ValueError as exc:
        raise AppError(
            404,
            "CASE_NOT_FOUND",
            "यह मामला नहीं मिला।",
            "Case not found.",
        ) from exc

    case = db.get(Case, case_id)
    if case is None:
        raise AppError(
            404,
            "CASE_NOT_FOUND",
            "यह मामला नहीं मिला।",
            "Case not found.",
        )
    return case
