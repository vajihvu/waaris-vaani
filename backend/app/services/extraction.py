"""
Extraction orchestrator, case-state builder, and DB <-> Domain synchronisation.

Pipeline:
  provider -> validate (Pydantic) -> normalise -> merge into Case -> classify (rules.py)
"""

from __future__ import annotations

import json
import pathlib
import time
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Case, PersonRow, QuestionRow
from app.schemas import (
    CaseStateOut,
    LLMExtractionOutput,
    PersonOut,
    QuestionOptionOut,
    QuestionOut,
    ReadbackOut,
    TreeOut,
)
from app.services.domain import Person
from app.services.fallback_parser import extract_fallback
from app.services.glossary import GLOSSARY, relation_label_hi
from app.services.providers.anthropic import AnthropicProvider
from app.services.providers.base import LLMProvider, ProviderUnavailable
from app.services.providers.none import NoneProvider
from app.services.providers.openai import OpenAIProvider
from app.services.pseudonymise import depseudonymise_dict, pseudonymise_text
from app.services.readback import generate_readback
from app.services.rules import classify
from app.services.tree import build_tree

_PROMPTS_DIR = pathlib.Path(__file__).parent.parent / "prompts"

_ESCALATION_MESSAGES_HI: dict[str, str] = {
    "adopted": "इस मामले में वकील या ऑपरेटर से सलाह लीजिए।",
    "second_marriage": "इस मामले में वकील या ऑपरेटर से सलाह लीजिए।",
    "other_religion": "यह अभी सिर्फ़ हिंदू परिवारों के लिए है। ऑपरेटर या वकील से सलाह लीजिए।",
    "will": "वसीयत हो तो वकील से सलाह लीजिए।",
    "dispute": "विवाद की स्थिति में वकील या ऑपरेटर से सलाह लीजिए।",
    "missing_person": "लापता व्यक्ति के मामले में वकील या ऑपरेटर से सलाह लीजिए।",
    "female_deceased": "अभी यह सिर्फ़ पुरुष मृतक के लिए है।",
}

_ALLOWED_RELATIONS = {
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
}


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def escalation_message_hi(flags: list[str]) -> str:
    for f in flags:
        if f in _ESCALATION_MESSAGES_HI:
            return _ESCALATION_MESSAGES_HI[f]
    return "इस मामले में वकील या ऑपरेटर से सलाह लीजिए।"


def get_llm_provider() -> LLMProvider:
    """Return the configured LLM provider, or NoneProvider when no key is set."""
    if not settings.llm_enabled:
        return NoneProvider()
    if settings.llm_provider == "anthropic":
        return AnthropicProvider(settings.anthropic_api_key, settings.llm_model)
    if settings.llm_provider == "openai":
        model = (
            settings.llm_model
            if not settings.llm_model.startswith("claude")
            else "gpt-4o-mini"
        )
        return OpenAIProvider(settings.openai_api_key, model)
    return NoneProvider()


def _load_extract_prompt(
    speaker_relation: str,
    deceased_name: str | None,
    transcript: str,
) -> str:
    template = (_PROMPTS_DIR / "extract.md").read_text(encoding="utf-8")
    return (
        template.replace("{speaker_relation}", speaker_relation)
        .replace("{deceased_name}", deceased_name or "मृतक")
        .replace("{glossary_json}", json.dumps(list(GLOSSARY.keys())[:40], ensure_ascii=False))
        .replace("{transcript}", transcript)
    )


async def run_extraction(
    transcript: str,
    speaker_relation: str,
    deceased_name: str | None,
) -> tuple[LLMExtractionOutput, str, bool, int]:
    """
    Run extraction via configured LLM provider, retrying once on invalid JSON/schema,
    then falling back to offline parser on error or timeout.
    Returns (validated_output, provider_used, retried, latency_ms).
    """
    start = time.perf_counter()
    provider = get_llm_provider()
    retried = False

    masked_text = transcript
    name_map: dict[str, str] = {}
    if settings.pseudonymise_names and settings.llm_enabled:
        masked_text, name_map = pseudonymise_text(transcript)

    prompt = _load_extract_prompt(speaker_relation, deceased_name, masked_text)
    schema = LLMExtractionOutput.model_json_schema()

    try:
        raw = await provider.complete_json(
            system="Return valid JSON only.",
            user=prompt,
            schema=schema,
            timeout_s=settings.llm_timeout_s,
        )
        try:
            if name_map:
                raw = depseudonymise_dict(raw, name_map)
            validated = LLMExtractionOutput.model_validate(raw)
            provider_used = "llm"
        except (ValidationError, json.JSONDecodeError, TypeError) as val_err:
            # Retry once with the validation error (NFR-R3, AI_VOICE_DESIGN.md §7)
            retried = True
            retry_prompt = f"{prompt}\n\nPrevious output failed validation: {val_err}. Fix JSON."
            raw2 = await provider.complete_json(
                system="Return valid JSON only.",
                user=retry_prompt,
                schema=schema,
                timeout_s=settings.llm_timeout_s,
            )
            if name_map:
                raw2 = depseudonymise_dict(raw2, name_map)
            validated = LLMExtractionOutput.model_validate(raw2)
            provider_used = "llm"
    except (ProviderUnavailable, Exception):
        raw_fb = extract_fallback(transcript, speaker_relation, deceased_name)
        validated = LLMExtractionOutput.model_validate(raw_fb)
        provider_used = "fallback"

    # Normalise any out-of-enum relation to "other" (SECURITY.md §4)
    for p in validated.persons:
        if p.relation_to_deceased not in _ALLOWED_RELATIONS:
            p.relation_to_deceased = "other"

    latency_ms = int((time.perf_counter() - start) * 1000)
    return validated, provider_used, retried, latency_ms


def rows_to_domain(rows: list[PersonRow]) -> list[Person]:
    """Convert ORM PersonRow objects to pure domain Person dataclasses."""
    id_to_local = {r.id: r.local_id for r in rows}
    return [
        Person(
            local_id=r.local_id,
            name=r.name,
            relation_to_deceased=r.relation_to_deceased,
            via_person_id=id_to_local.get(r.via_person_id) if r.via_person_id else None,
            alive=r.alive,
            marital_status=r.marital_status,  # type: ignore[arg-type]
            residence=r.residence,
            age_order=r.age_order,  # type: ignore[arg-type]
            confidence=r.confidence,
            heir_class=r.heir_class,  # type: ignore[arg-type]
            heir_reason_hi=r.heir_reason_hi,
            flagged=r.flagged,
            operator_ack=r.operator_ack,
        )
        for r in rows
    ]


def sync_classification_and_questions(case: Case, db: Session) -> None:
    """
    Re-run deterministic rules.classify() on all persons in `case`,
    update heir_class / flagged on PersonRow, and ensure open questions exist
    for any missing/ambiguous items (one open question surfaced at a time on read).
    """
    domain_persons = rows_to_domain(case.persons)
    classifications = {c.person_id: c for c in classify(domain_persons)}

    local_to_row = {r.local_id: r for r in case.persons}
    now = utcnow_iso()

    for r in case.persons:
        cls = classifications.get(r.local_id)
        if cls:
            r.heir_class = cls.heir_class
            r.heir_reason_hi = cls.reason_hi
        r.flagged = bool(
            r.confidence < 0.7
            or r.name is None
            or r.alive is None
            or r.relation_to_deceased == "other"
            or (cls and cls.heir_class == "UNKNOWN")
        )
        r.updated_at = now

    # Ensure questions exist for missing names / unknown alive / unknown relation
    existing_open_keys = {
        (q.type, q.target_person_id)
        for q in case.questions
        if q.status == "open"
    }
    already_answered_keys = {
        (q.type, q.target_person_id)
        for q in case.questions
        if q.status == "answered"
    }

    for r in case.persons:
        if r.name is None and r.relation_to_deceased in ("mother", "wife", "son", "daughter"):
            key = ("missing", r.id)
            if key not in existing_open_keys and key not in already_answered_keys:
                label = {
                    "mother": "माँ",
                    "wife": "पत्नी",
                    "son": "बेटे",
                    "daughter": "बेटी",
                }[r.relation_to_deceased]
                q = QuestionRow(
                    case_id=case.id,
                    type="missing",
                    text_hi=f"{label} का नाम क्या है?",
                    target_person_id=r.id,
                    options=[],
                    status="open",
                )
                db.add(q)
                case.questions.append(q)
                existing_open_keys.add(key)

        elif r.alive is None:
            key = ("missing", r.id)
            if key not in existing_open_keys and key not in already_answered_keys:
                who = r.name or relation_label_hi(r.relation_to_deceased)
                q = QuestionRow(
                    case_id=case.id,
                    type="missing",
                    text_hi=f"{who} अभी हैं या नहीं रहे?",
                    target_person_id=r.id,
                    options=[
                        {"value": "alive", "label_hi": "जीवित हैं"},
                        {"value": "deceased", "label_hi": "नहीं रहे"},
                    ],
                    status="open",
                )
                db.add(q)
                case.questions.append(q)
                existing_open_keys.add(key)

        elif r.relation_to_deceased == "other":
            key = ("relation", r.id)
            if key not in existing_open_keys and key not in already_answered_keys:
                who = r.name or "ये व्यक्ति"
                q = QuestionRow(
                    case_id=case.id,
                    type="relation",
                    text_hi=f"{who} आपके कौन हैं?",
                    target_person_id=r.id,
                    options=[],
                    status="open",
                )
                db.add(q)
                case.questions.append(q)
                existing_open_keys.add(key)

    _ = local_to_row  # keep reference clarity


def merge_extracted_persons(
    case: Case,
    extracted: LLMExtractionOutput,
    db: Session,
) -> None:
    """
    Merge extracted persons into case.persons (repeated narration adds new persons
    or updates matching (name, relation) without overwriting existing data silently).
    """
    existing_count = len(case.persons)
    local_map: dict[str, PersonRow] = {}
    new_rows: list[tuple[PersonRow, str | None]] = []

    for idx, ep in enumerate(extracted.persons):
        # Match existing person by (name.lower(), relation) if name is present
        match: PersonRow | None = None
        if ep.name:
            for existing in case.persons:
                if (
                    existing.name
                    and existing.name.lower() == ep.name.lower()
                    and existing.relation_to_deceased == ep.relation_to_deceased
                ):
                    match = existing
                    break

        if match is not None:
            if ep.residence and not match.residence:
                match.residence = ep.residence
            if ep.marital_status != "unknown" and match.marital_status == "unknown":
                match.marital_status = ep.marital_status
            if ep.age_order and not match.age_order:
                match.age_order = ep.age_order
            if ep.alive is not None and match.alive is None:
                match.alive = ep.alive
            local_map[ep.local_id] = match
        else:
            existing_count += 1
            lid = f"p{existing_count}"
            row = PersonRow(
                case_id=case.id,
                local_id=lid,
                name=ep.name,
                relation_to_deceased=ep.relation_to_deceased,
                alive=ep.alive,
                marital_status=ep.marital_status,
                residence=ep.residence,
                age_order=ep.age_order,
                confidence=ep.confidence,
            )
            db.add(row)
            db.flush()  # assign row.id for via_person_id links
            case.persons.append(row)
            local_map[ep.local_id] = row
            new_rows.append((row, ep.via))

    # Resolve via links using local_map
    for row, via_local in new_rows:
        if via_local and via_local in local_map:
            row.via_person_id = local_map[via_local].id


def build_case_state(case: Case) -> CaseStateOut:
    """Assemble the full CaseStateOut payload (single source of truth for frontend)."""
    domain_persons = rows_to_domain(case.persons)
    id_to_local = {r.id: r.local_id for r in case.persons}

    persons_out = [
        PersonOut(
            local_id=r.local_id,
            name=r.name,
            relation_to_deceased=r.relation_to_deceased,
            relation_label_hi=relation_label_hi(r.relation_to_deceased),
            via=id_to_local.get(r.via_person_id) if r.via_person_id else None,
            alive=r.alive,
            marital_status=r.marital_status,  # type: ignore[arg-type]
            residence=r.residence,
            age_order=r.age_order,  # type: ignore[arg-type]
            confidence=r.confidence,
            flagged=r.flagged,
            operator_ack=r.operator_ack,
            heir_class=(r.heir_class or "UNKNOWN"),  # type: ignore[arg-type]
            heir_reason_hi=r.heir_reason_hi or "",
        )
        for r in case.persons
    ]

    # Surface one open question at a time (AI_VOICE_DESIGN.md §5)
    open_qs = [q for q in case.questions if q.status == "open"]
    questions_out: list[QuestionOut] = []
    if open_qs:
        q = open_qs[0]
        questions_out.append(
            QuestionOut(
                id=q.id,
                type=q.type,  # type: ignore[arg-type]
                text_hi=q.text_hi,
                target=id_to_local.get(q.target_person_id) if q.target_person_id else None,
                options=[QuestionOptionOut(**opt) for opt in (q.options or [])],
                status=q.status,  # type: ignore[arg-type]
            )
        )

    tree_data = build_tree(case.deceased_name, domain_persons)
    rb_data = generate_readback(case.deceased_name, domain_persons)

    return CaseStateOut(
        id=case.id,
        status=case.status,  # type: ignore[arg-type]
        deceased_name=case.deceased_name,
        speaker_relation=case.speaker_relation,  # type: ignore[arg-type]
        flags=list(case.flags or []),
        persons=persons_out,
        questions=questions_out,
        tree=TreeOut(**tree_data),
        readback=ReadbackOut(**rb_data),
        provider=case.provider,
        version=case.version,
        expires_at=case.expires_at,
    )


def replace_persons_from_snapshot(
    case: Case,
    snapshot: list[dict[str, Any]],
    db: Session,
) -> None:
    """Restore case.persons from a ChangeLog before_snapshot (for undo)."""
    for q in list(case.questions):
        if q.status == "open":
            db.delete(q)
            case.questions.remove(q)

    for existing in list(case.persons):
        db.delete(existing)
    db.flush()
    case.persons.clear()

    local_map: dict[str, PersonRow] = {}
    via_pending: list[tuple[PersonRow, str | None]] = []

    for item in snapshot:
        row = PersonRow(
            case_id=case.id,
            local_id=item["local_id"],
            name=item.get("name"),
            relation_to_deceased=item["relation_to_deceased"],
            alive=item.get("alive"),
            marital_status=item.get("marital_status", "unknown"),
            residence=item.get("residence"),
            age_order=item.get("age_order"),
            confidence=item.get("confidence", 0.6),
            heir_class=item.get("heir_class"),
            heir_reason_hi=item.get("heir_reason_hi"),
            flagged=item.get("flagged", False),
            operator_ack=item.get("operator_ack", False),
        )
        db.add(row)
        db.flush()
        case.persons.append(row)
        local_map[row.local_id] = row
        via_pending.append((row, item.get("via_person_id")))

    for row, via_local in via_pending:
        if via_local and via_local in local_map:
            row.via_person_id = local_map[via_local].id
