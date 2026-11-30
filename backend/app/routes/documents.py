"""Document & read-only view routes: tree, heirs, checklist, affidavit, export."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse, PlainTextResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.routes.deps import get_case_or_404
from app.services.documents import (
    build_affidavit_html,
    build_affidavit_text,
    build_checklist,
)
from app.services.extraction import rows_to_domain
from app.services.glossary import relation_label_hi
from app.services.rules import class_ii_applicable, classify, indicative_shares
from app.services.tree import build_tree

router = APIRouter(prefix="/cases", tags=["documents"])


@router.get("/{case_id}/tree")
async def get_tree(
    case_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = get_case_or_404(case_id, db)
    return build_tree(case.deceased_name, rows_to_domain(case.persons))


@router.get("/{case_id}/heirs")
async def get_heirs(
    case_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = get_case_or_404(case_id, db)
    domain_persons = rows_to_domain(case.persons)
    classifications = classify(domain_persons)

    class_i = []
    other = []
    unknown = []
    class_ii_list = []

    for r in case.persons:
        entry = {
            "local_id": r.local_id,
            "name": r.name,
            "relation_to_deceased": r.relation_to_deceased,
            "relation_hi": relation_label_hi(r.relation_to_deceased),
            "alive": r.alive,
            "flagged": r.flagged,
            "heir_class": r.heir_class,
            "heir_reason_hi": r.heir_reason_hi,
        }
        if r.heir_class == "I":
            class_i.append(entry)
        elif r.heir_class == "II":
            class_ii_list.append(entry)
        elif r.heir_class == "UNKNOWN":
            unknown.append(entry)
        elif r.heir_class == "OTHER":
            other.append(entry)

    ii_ok = class_ii_applicable(classifications)
    any_flagged = any(r.flagged for r in case.persons)

    shares_block: dict[str, Any]
    if case.status == "ESCALATED":
        shares_block = {"enabled": False, "reason": "escalated case"}
    elif any_flagged or unknown:
        shares_block = {"enabled": False, "reason": "flagged persons present"}
    else:
        raw_shares = indicative_shares(domain_persons)
        if raw_shares is None:
            shares_block = {"enabled": False, "reason": "shares cannot be shown safely"}
        else:
            shares_block = {
                "enabled": True,
                "reason": "indicative only",
                "shares": {k: str(v) for k, v in raw_shares.items()},
            }

    return {
        "class_i": class_i,
        "class_ii": {
            "applicable": ii_ok,
            "members": class_ii_list,
            "note_hi": (
                "पहली श्रेणी के वारिस न होने पर दूसरी श्रेणी लागू होती है।"
                if ii_ok
                else "पहली श्रेणी के वारिस होने पर लागू नहीं।"
            ),
        },
        "other": other,
        "unknown": unknown,
        "indicative_shares": shares_block,
    }


@router.get("/{case_id}/checklist")
async def get_checklist(
    case_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = get_case_or_404(case_id, db)
    return {"items": build_checklist(case.persons)}


@router.get("/{case_id}/affidavit", response_model=None)
async def get_affidavit(
    case_id: str,
    format: Literal["json", "html", "text"] = Query(default="json"),
    db: Session = Depends(get_db),
) -> dict[str, Any] | HTMLResponse | PlainTextResponse:
    case = get_case_or_404(case_id, db)
    if format == "html":
        return HTMLResponse(content=build_affidavit_html(case, case.persons))
    text = build_affidavit_text(case, case.persons)
    if format == "text":
        return PlainTextResponse(content=text)
    return {"text": text}


@router.get("/{case_id}/export")
async def export_case(
    case_id: str,
    redact: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    case = get_case_or_404(case_id, db)
    return {
        "id": case.id,
        "status": case.status,
        "deceased_name": case.deceased_name,
        "speaker_relation": case.speaker_relation,
        "flags": case.flags,
        "version": case.version,
        "expires_at": case.expires_at,
        "persons": [
            {
                "local_id": p.local_id,
                "name": p.name,
                "relation_to_deceased": p.relation_to_deceased,
                "alive": p.alive,
                "marital_status": p.marital_status,
                "residence": p.residence,
                "age_order": p.age_order,
                "heir_class": p.heir_class,
                "flagged": p.flagged,
            }
            for p in case.persons
        ],
        "questions": [
            {
                "id": q.id,
                "type": q.type,
                "text_hi": q.text_hi,
                "status": q.status,
                "answer": q.answer,
            }
            for q in case.questions
        ],
        "change_log": [
            {
                "id": c.id,
                "ops": c.ops,
                "created_at": c.created_at,
                **({} if redact else {"utterance_id": c.utterance_id}),
            }
            for c in case.change_logs
        ],
    }
