"""Case lifecycle routes: create, get, delete, confirm."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Case
from app.routes.deps import bump_metric, get_case_or_404
from app.schemas import (
    AppError,
    CaseStateOut,
    ConfirmRequest,
    CreateCaseRequest,
    CreateCaseResponse,
)
from app.services.extraction import build_case_state, utcnow_iso

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CreateCaseResponse)
async def create_case(
    body: CreateCaseRequest,
    db: Session = Depends(get_db),
) -> CreateCaseResponse:
    if not body.consent_given:
        raise AppError(
            400,
            "CONSENT_REQUIRED",
            "आगे बढ़ने के लिए आपकी सहमति ज़रूरी है।",
            "Consent is required before creating a case.",
        )

    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=settings.retention_hours)
    case = Case(
        id=str(uuid.uuid4()),
        deceased_name=body.deceased_name.strip() if body.deceased_name else None,
        speaker_relation=body.speaker_relation,
        status="CREATED",
        consent_given=True,
        created_at=now.isoformat(),
        updated_at=now.isoformat(),
        expires_at=expires.isoformat(),
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    bump_metric("cases")

    return CreateCaseResponse(
        id=case.id,
        status="CREATED",
        expires_at=case.expires_at,
    )


@router.get("/{case_id}", response_model=CaseStateOut)
async def get_case(
    case_id: str,
    db: Session = Depends(get_db),
) -> CaseStateOut:
    case = get_case_or_404(case_id, db)
    return build_case_state(case)


@router.delete("/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_case(
    case_id: str,
    db: Session = Depends(get_db),
) -> Response:
    case = get_case_or_404(case_id, db)
    db.delete(case)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{case_id}/confirm", response_model=CaseStateOut)
async def confirm_case(
    case_id: str,
    body: ConfirmRequest,
    db: Session = Depends(get_db),
) -> CaseStateOut:
    case = get_case_or_404(case_id, db)

    if case.status == "ESCALATED":
        raise AppError(
            409,
            "ESCALATED",
            "यह मामला जटिल है, इसे आगे नहीं बढ़ाया जा सकता। कृपया वकील से सलाह लें।",
            "Escalated case cannot be confirmed.",
        )

    open_qs = [q for q in case.questions if q.status == "open"]
    if open_qs:
        raise AppError(
            409,
            "OPEN_QUESTIONS",
            "कृपया पहले बचे हुए सवालों का जवाब दें।",
            "Open questions must be answered before confirming.",
        )

    unacked_flagged = [p for p in case.persons if p.flagged and not p.operator_ack]
    if unacked_flagged and not body.operator_ack_flagged:
        raise AppError(
            409,
            "FLAGGED_NOT_ACKNOWLEDGED",
            "कुछ जानकारी जाँच के लिए चिह्नित है। कृपया ऑपरेटर से सत्यापित करवाएँ।",
            "Flagged persons must be acknowledged by the operator.",
        )

    for p in unacked_flagged:
        p.operator_ack = True

    case.status = "DOCUMENTS_READY"
    case.version += 1
    case.updated_at = utcnow_iso()
    db.commit()
    db.refresh(case)
    return build_case_state(case)
