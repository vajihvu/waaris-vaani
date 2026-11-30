"""
Patch applier (apply_ops) with undo snapshot, plus rule-based fallback
correction parser for common Hindi correction utterances.
"""

from __future__ import annotations

import copy
import re
from dataclasses import asdict
from typing import Any

from app.services.domain import Person, SpeakerRelation
from app.services.glossary import GLOSSARY, resolve_relation


def apply_ops(
    persons: list[Person],
    ops: list[dict[str, Any]],
) -> tuple[list[Person], list[dict[str, Any]]]:
    """
    Apply patch operations (update, add, remove, relink) to a list of Persons.
    Returns (new_persons_list, before_snapshot_for_undo).
    """
    before_snapshot = [asdict(p) for p in persons]
    updated = [copy.deepcopy(p) for p in persons]

    def _next_local_id() -> str:
        max_n = 0
        for p in updated:
            if p.local_id.startswith("p") and p.local_id[1:].isdigit():
                max_n = max(max_n, int(p.local_id[1:]))
        return f"p{max_n + 1}"

    for op_item in ops:
        op = op_item.get("op")
        target = op_item.get("target")
        fields = op_item.get("fields", {})

        if op == "update" and target:
            for p in updated:
                if p.local_id == target:
                    for k, v in fields.items():
                        if k == "via":
                            p.via_person_id = v
                        elif hasattr(p, k):
                            setattr(p, k, v)
                    break

        elif op == "add":
            new_p = Person(
                local_id=_next_local_id(),
                name=fields.get("name"),
                relation_to_deceased=fields.get("relation_to_deceased", "other"),
                via_person_id=fields.get("via"),
                alive=fields.get("alive", True),
                marital_status=fields.get("marital_status", "unknown"),
                residence=fields.get("residence"),
                age_order=fields.get("age_order"),
                confidence=fields.get("confidence", 0.9),
            )
            updated.append(new_p)

        elif op == "remove" and target:
            updated = [p for p in updated if p.local_id != target]

        elif op == "relink" and target:
            for p in updated:
                if p.local_id == target:
                    if "via" in fields:
                        p.via_person_id = fields["via"]
                    if "relation_to_deceased" in fields:
                        p.relation_to_deceased = fields["relation_to_deceased"]
                    break

    return updated, before_snapshot


def parse_correction_fallback(
    utterance: str,
    persons: list[Person],
    speaker_relation: SpeakerRelation | str,
) -> dict[str, Any]:
    """
    Rule-based correction parser for the offline fallback path.
    Handles:
    - "Nahi, X chhota hai" / "X bada hai"
    - "X ki shaadi Y mein hui"
    - "ek aur beti hai, Z" / "ek aur beta hai, Z"
    - "saas ka naam Z hai"
    - "X guzar gaya" / "X nahi rahe"
    """
    text = utterance.strip()
    lower = text.lower()
    ops: list[dict[str, Any]] = []

    def _find_by_name(name: str) -> list[Person]:
        nl = name.strip().lower()
        return [p for p in persons if p.name and p.name.lower() == nl]

    # 1. "ek aur <relation> hai, <Name>"
    m_add = re.search(
        r"\bek\s+aur\s+([a-z]+)\s+(?:hai|hain)[,\s]+([A-Za-z]+)",
        text,
        flags=re.IGNORECASE,
    )
    if m_add:
        term, name = m_add.group(1), m_add.group(2)
        rel = resolve_relation(speaker_relation, term)
        ops.append(
            {
                "op": "add",
                "target": None,
                "fields": {"name": name, "relation_to_deceased": rel, "alive": True},
            }
        )
        return {"ops": ops, "clarification": None}

    # 2. "<term> ka naam <Name> hai"
    m_name = re.search(
        r"\b([a-z]+)\s+ka\s+naam\s+([A-Za-z]+)(?:\s+hai)?",
        text,
        flags=re.IGNORECASE,
    )
    if m_name and m_name.group(1).lower() in GLOSSARY:
        rel = resolve_relation(speaker_relation, m_name.group(1))
        new_name = m_name.group(2)
        matches = [p for p in persons if p.relation_to_deceased == rel]
        if len(matches) == 1:
            ops.append(
                {"op": "update", "target": matches[0].local_id, "fields": {"name": new_name}}
            )
            return {"ops": ops, "clarification": None}

    # 3. "<Name> ki shaadi <Place> mein hui"
    m_marry = re.search(
        r"\b([A-Za-z]+)\s+ki\s+shaadi\s+([A-Za-z]+)\s+mein\b",
        text,
        flags=re.IGNORECASE,
    )
    if m_marry:
        name, place = m_marry.group(1), m_marry.group(2)
        matches = _find_by_name(name)
        if len(matches) == 1:
            ops.append(
                {
                    "op": "update",
                    "target": matches[0].local_id,
                    "fields": {"marital_status": "married", "residence": place},
                }
            )
            return {"ops": ops, "clarification": None}

    # 4. "<Name> guzar gaya / nahi rahe"
    if any(k in lower for k in ("guzar", "nahi rahe", "nahi rahi", "mar gaya")):
        for p in persons:
            if p.name and re.search(rf"\b{re.escape(p.name.lower())}\b", lower):
                ops.append({"op": "update", "target": p.local_id, "fields": {"alive": False}})
                return {"ops": ops, "clarification": None}

    # 5. "Nahi, <Name> chhota/bada hai"
    m_order = re.search(
        r"\b([A-Za-z]+)\s+(chhota|chhote|bada|bade)\s+(?:hai|hain)\b",
        text,
        flags=re.IGNORECASE,
    )
    if m_order:
        name, marker = m_order.group(1), m_order.group(2).lower()
        order = "younger" if marker.startswith("chhot") else "elder"
        other_order = "elder" if order == "younger" else "younger"
        matches = _find_by_name(name)
        if len(matches) > 1:
            return {
                "ops": [],
                "clarification": {
                    "text_hi": f"कौन सा {name}? बड़ा या छोटा?",
                    "options": [{"value": p.local_id, "label_hi": p.local_id} for p in matches],
                },
            }
        if len(matches) == 1:
            target = matches[0]
            ops.append({"op": "update", "target": target.local_id, "fields": {"age_order": order}})
            # Update sibling of same relation if there is exactly one other
            siblings = [
                p
                for p in persons
                if p.relation_to_deceased == target.relation_to_deceased
                and p.local_id != target.local_id
            ]
            if len(siblings) == 1:
                ops.append(
                    {
                        "op": "update",
                        "target": siblings[0].local_id,
                        "fields": {"age_order": other_order},
                    }
                )
            return {"ops": ops, "clarification": None}

    return {"ops": [], "clarification": None}
