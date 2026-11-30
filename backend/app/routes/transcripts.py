"""Narration routes: POST /cases/{id}/transcripts and POST /cases/{id}/audio."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Utterance
from app.routes.deps import bump_metric, get_case_or_404
from app.schemas import (
    AppError,
    ExtractionMetaOut,
    PostTranscriptRequest,
    TranscriptResponseOut,
)
from app.services.extraction import (
    build_case_state,
    escalation_message_hi,
    merge_extracted_persons,
    run_extraction,
    sync_classification_and_questions,
    utcnow_iso,
)
from app.services.fallback_parser import AudioUnclear

router = APIRouter(prefix="/cases", tags=["narration"])

MAX_TRANSCRIPT_CHARS = 4000


@router.post("/{case_id}/transcripts", response_model=TranscriptResponseOut)
async def post_transcript(
    case_id: str,
    body: PostTranscriptRequest,
    db: Session = Depends(get_db),
) -> TranscriptResponseOut:
    case = get_case_or_404(case_id, db)

    if len(body.text) > MAX_TRANSCRIPT_CHARS:
        raise AppError(
            413,
            "TEXT_TOO_LONG",
            "आवाज़ बहुत लंबी है। कृपया थोड़ा-थोड़ा करके बताइए।",
            "Transcript exceeds 4,000 character limit.",
        )

    try:
        extracted, provider_used, retried, latency_ms = await run_extraction(
            body.text,
            case.speaker_relation,
            case.deceased_name,
        )
    except AudioUnclear:
        case.status = "NARRATING"
        case.updated_at = utcnow_iso()
        db.commit()
        db.refresh(case)
        bump_metric("stt_failures")
        state = build_case_state(case)
        return TranscriptResponseOut(
            **state.model_dump(),
            extraction=ExtractionMetaOut(provider="fallback", retried=False, latency_ms=0),
            notice="AUDIO_UNCLEAR",
        )

    # Persist utterance
    utt = Utterance(
        case_id=case.id,
        kind="narration",
        text=body.text,
        source=body.source,
        stt_confidence=body.stt_confidence,
    )
    db.add(utt)

    # Merge persons & update flags
    merge_extracted_persons(case, extracted, db)

    existing_flags = set(case.flags or [])
    new_flags = list(existing_flags | set(extracted.flags))
    case.flags = new_flags
    case.provider = provider_used
    case.version += 1
    case.updated_at = utcnow_iso()

    sync_classification_and_questions(case, db)

    referral_hi: str | None = None
    if new_flags:
        case.status = "ESCALATED"
        referral_hi = escalation_message_hi(new_flags)
        bump_metric("escalations")
    else:
        case.status = "REVIEWING"

    bump_metric("extractions")
    if provider_used == "fallback":
        bump_metric("fallback_used")

    db.commit()
    db.refresh(case)

    state = build_case_state(case)
    return TranscriptResponseOut(
        **state.model_dump(),
        extraction=ExtractionMetaOut(
            provider=provider_used,
            retried=retried,
            latency_ms=latency_ms,
        ),
        referral_hi=referral_hi,
    )


@router.post("/{case_id}/audio", response_model=TranscriptResponseOut)
async def post_audio(
    case_id: str,
    file: UploadFile = File(...),  # noqa: B008
    db: Session = Depends(get_db),
) -> TranscriptResponseOut:
    _ = get_case_or_404(case_id, db)
    _ = file
    if not settings.stt_server_enabled:
        raise AppError(
            501,
            "STT_UNAVAILABLE",
            "सर्वर पर आवाज़ पहचान सेट नहीं है।",
            "Server speech-to-text key not set.",
        )
    raise AppError(
        501,
        "STT_UNAVAILABLE",
        "सर्वर पर आवाज़ पहचान अभी उपलब्ध नहीं है।",
        "Server speech-to-text is not yet enabled.",
    )
