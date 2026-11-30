"""
Deterministic family tree layout builder (FRONTEND.md §6, API_SPEC.md §5).

Row 0: Father, Mother
Row 1: Deceased --- Wife (and siblings if any)
Row 2: Children (sons, daughters)
Row 3: Grandchildren / widow of predeceased son (under their via_person_id)
"""

from __future__ import annotations

from typing import Any

from app.services.domain import Person
from app.services.glossary import relation_label_hi


def build_tree(
    deceased_name: str | None,
    persons: list[Person],
) -> dict[str, list[dict[str, Any]]]:
    """Build deterministic nodes and edges for SVG rendering."""
    nodes: list[dict[str, Any]] = [
        {
            "id": "deceased",
            "label": deceased_name or "मृतक",
            "kind": "deceased",
            "alive": False,
            "x": 0.0,
            "y": 1,
        }
    ]
    edges: list[dict[str, str]] = []

    parents = [p for p in persons if p.relation_to_deceased in ("father", "mother")]
    spouses = [p for p in persons if p.relation_to_deceased == "wife"]
    children = [p for p in persons if p.relation_to_deceased in ("son", "daughter")]
    row3 = [
        p
        for p in persons
        if p.relation_to_deceased
        in (
            "grandson_via_son",
            "granddaughter_via_son",
            "grandson_via_daughter",
            "granddaughter_via_daughter",
            "daughter_in_law_widow",
        )
    ]
    others = [
        p
        for p in persons
        if p not in parents and p not in spouses and p not in children and p not in row3
    ]

    # Row 0: parents
    for idx, p in enumerate(parents):
        x = -1.0 if p.relation_to_deceased == "father" else 1.0
        if len(parents) > 2:
            x = (idx - (len(parents) - 1) / 2) * 1.5
        nodes.append(
            {
                "id": p.local_id,
                "label": p.name or relation_label_hi(p.relation_to_deceased),
                "kind": p.relation_to_deceased,
                "alive": p.alive,
                "x": x,
                "y": 0,
            }
        )
        edges.append({"from": p.local_id, "to": "deceased", "type": "parent"})

    # Row 1: spouse(s) and others
    for idx, p in enumerate(spouses):
        x = 1.5 + idx * 1.5
        nodes.append(
            {
                "id": p.local_id,
                "label": p.name or relation_label_hi(p.relation_to_deceased),
                "kind": p.relation_to_deceased,
                "alive": p.alive,
                "x": x,
                "y": 1,
            }
        )
        edges.append({"from": "deceased", "to": p.local_id, "type": "spouse"})

    for idx, p in enumerate(others):
        x = -1.5 - idx * 1.5
        nodes.append(
            {
                "id": p.local_id,
                "label": p.name or relation_label_hi(p.relation_to_deceased),
                "kind": p.relation_to_deceased,
                "alive": p.alive,
                "x": x,
                "y": 1,
            }
        )
        edges.append({"from": "deceased", "to": p.local_id, "type": "other"})

    # Row 2: children centered around x=0
    child_x: dict[str, float] = {}
    n_ch = len(children)
    for idx, p in enumerate(children):
        x = (idx - (n_ch - 1) / 2) * 1.5 if n_ch > 1 else 0.0
        child_x[p.local_id] = x
        nodes.append(
            {
                "id": p.local_id,
                "label": p.name or relation_label_hi(p.relation_to_deceased),
                "kind": p.relation_to_deceased,
                "alive": p.alive,
                "x": x,
                "y": 2,
            }
        )
        edges.append({"from": "deceased", "to": p.local_id, "type": "parent"})

    # Row 3: grandchildren / widowed daughter-in-law under their parent
    for idx, p in enumerate(row3):
        parent_id = p.via_person_id if p.via_person_id in child_x else "deceased"
        base_x = child_x.get(parent_id, 0.0)
        # Offset siblings under the same parent
        same_parent = [r for r in row3 if r.via_person_id == p.via_person_id]
        sub_idx = same_parent.index(p)
        x = base_x + (sub_idx - (len(same_parent) - 1) / 2) * 1.2
        nodes.append(
            {
                "id": p.local_id,
                "label": p.name or relation_label_hi(p.relation_to_deceased),
                "kind": p.relation_to_deceased,
                "alive": p.alive,
                "x": x,
                "y": 3,
            }
        )
        edges.append({"from": parent_id, "to": p.local_id, "type": "parent"})

    return {"nodes": nodes, "edges": edges}
