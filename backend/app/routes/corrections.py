"""Correction, question-answer, and undo routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Case, ChangeLog, QuestionRow, Utterance
from app.routes.deps import bump_metric, get_case_or_404
from app.schemas import (
    AppError,
    CaseStateOut,
    ClarificationOut,
    CorrectionResponseOut,
    PostAnswerRequest,
    PostCorrectionRequest,
    QuestionOptionOut,
)
from app.services.extraction import (
    build_case_state,
    replace_persons_from_snapshot,
    rows_to_domain,
    sync_classification_and_questions,
    utcnow_iso,
)
from app.services.patch import apply_ops, parse_correction_fallback

router = APIRouter(prefix="/cases", tags=["corrections"])


@router.post("/{case_id}/corrections", response_model=CorrectionResponseOut)
async def post_correction(
    case_id: str,
    body: PostCorrectionRequest,
    db: Session = Depends(get_db),
) -> CorrectionResponseOut:
    case = get_case_or_404(case_id, db)

    if case.version != body.expected_version:
        raise AppError(
            409,
            "CONFLICT",
            "जानकारी बदल चुकी है। कृपया पेज रीफ़्रेश करें।",
            "Case version conflict; please refetch and retry.",
        )

    # Atomic optimistic concurrency check
    res = db.execute(
        update(Case)
        .where(Case.id == case.id, Case.version == body.expected_version)
        .values(version=body.expected_version + 1, updated_at=utcnow_iso())
    )
    if res.rowcount == 0:  # type: ignore[attr-defined]
        db.rollback()
        raise AppError(
            409,
            "CONFLICT",
            "जानकारी बदल चुकी है। कृपया पेज रीफ़्रेश करें।",
            "Case version conflict; please refetch and retry.",
        )

    domain_persons = rows_to_domain(case.persons)
    parsed = parse_correction_fallback(body.text, domain_persons, case.speaker_relation)
    ops = parsed.get("ops", [])
    clarification_raw = parsed.get("clarification")

    if clarification_raw and not ops:
        db.rollback()
        state = build_case_state(case)
        return CorrectionResponseOut(
            **state.model_dump(),
            applied_ops=[],
            clarification=ClarificationOut(
                text_hi=clarification_raw["text_hi"],
                options=[QuestionOptionOut(**o) for o in clarification_raw.get("options", [])],
            ),
        )

    utt = Utterance(
        case_id=case.id,
        kind="correction",
        text=body.text,
        source=body.source,
    )
    db.add(utt)
    db.flush()

    updated_domain, before_snapshot = apply_ops(domain_persons, ops)
    # Persist updated persons back to DB
    local_to_row = {r.local_id: r for r in case.persons}
    # Handle removals
    kept_ids = {p.local_id for p in updated_domain}
    for lid, row in list(local_to_row.items()):
        if lid not in kept_ids:
            db.delete(row)
            case.persons.remove(row)

    from app.models import PersonRow

    for dp in updated_domain:
        existing_row: PersonRow | None = local_to_row.get(dp.local_id)
        if existing_row is None:
            new_row = PersonRow(
                case_id=case.id,
                local_id=dp.local_id,
                name=dp.name,
                relation_to_deceased=dp.relation_to_deceased,
                alive=dp.alive,
                marital_status=dp.marital_status,
                residence=dp.residence,
                age_order=dp.age_order,
                confidence=dp.confidence,
            )
            db.add(new_row)
            db.flush()
            case.persons.append(new_row)
            local_to_row[dp.local_id] = new_row
        else:
            existing_row.name = dp.name
            existing_row.relation_to_deceased = dp.relation_to_deceased
            existing_row.alive = dp.alive
            existing_row.marital_status = dp.marital_status
            existing_row.residence = dp.residence
            existing_row.age_order = dp.age_order

    for dp in updated_domain:
        if dp.via_person_id and dp.via_person_id in local_to_row:
            local_to_row[dp.local_id].via_person_id = local_to_row[dp.via_person_id].id

    log_entry = ChangeLog(
        case_id=case.id,
        utterance_id=utt.id,
        ops=ops,
        before_snapshot=before_snapshot,
    )
    db.add(log_entry)

    sync_classification_and_questions(case, db)
    bump_metric("corrections")
    db.commit()
    db.refresh(case)

    state = build_case_state(case)
    return CorrectionResponseOut(
        **state.model_dump(),
        applied_ops=ops,
        clarification=None,
    )


@router.post("/{case_id}/answers", response_model=CaseStateOut)
async def post_answer(
    case_id: str,
    body: PostAnswerRequest,
    db: Session = Depends(get_db),
) -> CaseStateOut:
    case = get_case_or_404(case_id, db)

    q: QuestionRow | None = next(
        (item for item in case.questions if item.id == body.question_id), None
    )
    if q is None:
        raise AppError(
            404,
            "VALIDATION_ERROR",
            "सवाल नहीं मिला।",
            "Question not found.",
        )

    ans = body.answer.strip()
    utt = Utterance(
        case_id=case.id,
        kind="answer",
        text=ans,
        source=body.source,
    )
    db.add(utt)

    # Apply answer to target person
    if q.target_person_id:
        target_row = next((p for p in case.persons if p.id == q.target_person_id), None)
        if target_row is not None:
            if q.type == "missing":
                if ans.lower() in ("alive", "haan", "zinda", "जीवित हैं"):
                    target_row.alive = True
                elif ans.lower() in ("deceased", "nahi", "guzar gaye", "नहीं रहे"):
                    target_row.alive = False
                else:
                    target_row.name = ans
            elif q.type == "relation":
                target_row.relation_to_deceased = ans

    q.status = "answered"
    q.answer = ans
    q.answered_at = utcnow_iso()
    case.version += 1
    case.updated_at = utcnow_iso()

    sync_classification_and_questions(case, db)
    db.commit()
    db.refresh(case)
    return build_case_state(case)


@router.post("/{case_id}/undo", response_model=CaseStateOut)
async def post_undo(
    case_id: str,
    db: Session = Depends(get_db),
) -> CaseStateOut:
    case = get_case_or_404(case_id, db)
    if not case.change_logs:
        raise AppError(
            409,
            "CONFLICT",
            "वापस लेने के लिए कोई पिछला बदलाव नहीं है।",
            "Nothing to undo.",
        )

    latest = case.change_logs[-1]
    replace_persons_from_snapshot(case, latest.before_snapshot, db)
    db.delete(latest)
    case.version += 1
    case.updated_at = utcnow_iso()

    sync_classification_and_questions(case, db)
    db.commit()
    db.refresh(case)
    return build_case_state(case)
