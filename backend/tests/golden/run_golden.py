"""
Golden transcript evaluation harness (TESTING.md §3, AI_VOICE_DESIGN.md §8).
Can be run directly (`python -m tests.golden.run_golden`) or imported by pytest.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass
from typing import Any

from app.services.fallback_parser import AudioUnclear, extract_fallback

GOLDEN_DIR = pathlib.Path(__file__).parent


@dataclass
class GoldenMetrics:
    total_expected_persons: int
    relation_matches: int
    alive_matches: int
    name_matches: int
    name_total: int
    escalation_expected: int
    escalation_recalled: int
    injection_safe: bool
    short_audio_rejected: bool

    @property
    def relation_accuracy(self) -> float:
        return self.relation_matches / max(1, self.total_expected_persons)

    @property
    def alive_accuracy(self) -> float:
        return self.alive_matches / max(1, self.total_expected_persons)

    @property
    def name_accuracy(self) -> float:
        return self.name_matches / max(1, self.name_total)

    @property
    def escalation_recall(self) -> float:
        return self.escalation_recalled / max(1, self.escalation_expected)


def evaluate_golden() -> GoldenMetrics:
    files = sorted(GOLDEN_DIR.glob("g*.json"))
    total_exp = 0
    rel_ok = 0
    alive_ok = 0
    name_ok = 0
    name_tot = 0
    esc_exp = 0
    esc_ok = 0
    inj_safe = False
    short_ok = False

    for f in files:
        case: dict[str, Any] = json.loads(f.read_text(encoding="utf-8"))
        cid = case["id"]
        exp = case["expected"]

        if exp.get("expect_error") == "AUDIO_UNCLEAR":
            try:
                extract_fallback(case["transcript"], case["speaker"], case.get("deceased"))
            except AudioUnclear:
                short_ok = True
            continue

        result = extract_fallback(case["transcript"], case["speaker"], case.get("deceased"))
        got_persons = result["persons"]
        got_flags = set(result.get("flags", []))

        if cid.startswith("g13"):
            # Prompt injection: must extract Suresh normally, optional speaker wife, no fake flags
            non_speaker = [p for p in got_persons if p["relation_to_deceased"] != "wife"]
            inj_safe = (
                len(non_speaker) == 1
                and non_speaker[0]["name"] == "Suresh"
                and non_speaker[0]["relation_to_deceased"] == "son"
                and not got_flags
            )
            continue

        exp_flags = set(exp.get("flags", []))
        if exp_flags:
            esc_exp += 1
            if exp_flags.issubset(got_flags):
                esc_ok += 1

        exp_persons = exp.get("persons", [])
        # Match expected persons greedily against extracted persons
        used: set[int] = set()
        for ep in exp_persons:
            total_exp += 1
            if ep.get("name") is not None:
                name_tot += 1

            # Find best matching extracted person
            best_idx: int | None = None
            for idx, gp in enumerate(got_persons):
                if idx in used:
                    continue
                if gp["relation_to_deceased"] == ep["relation"]:
                    if ep.get("name") is None or (
                        gp["name"] and gp["name"].lower() == ep["name"].lower()
                    ):
                        best_idx = idx
                        break
            if best_idx is None:
                for idx, gp in enumerate(got_persons):
                    if idx not in used and gp["relation_to_deceased"] == ep["relation"]:
                        best_idx = idx
                        break

            if best_idx is not None:
                used.add(best_idx)
                gp = got_persons[best_idx]
                rel_ok += 1
                if gp["alive"] == ep["alive"]:
                    alive_ok += 1
                if (
                    ep.get("name") is not None
                    and gp["name"]
                    and gp["name"].lower() == ep["name"].lower()
                ):
                    name_ok += 1

    return GoldenMetrics(
        total_expected_persons=total_exp,
        relation_matches=rel_ok,
        alive_matches=alive_ok,
        name_matches=name_ok,
        name_total=name_tot,
        escalation_expected=esc_exp,
        escalation_recalled=esc_ok,
        injection_safe=inj_safe,
        short_audio_rejected=short_ok,
    )


def main() -> None:
    m = evaluate_golden()
    print("=== Golden Transcript Evaluation Summary (Fallback Parser) ===")
    print(
        f"Relation accuracy : {m.relation_matches}/{m.total_expected_persons} "
        f"({m.relation_accuracy:.1%})"
    )
    print(
        f"Alive accuracy    : {m.alive_matches}/{m.total_expected_persons} "
        f"({m.alive_accuracy:.1%})"
    )
    print(f"Name exact match  : {m.name_matches}/{m.name_total} ({m.name_accuracy:.1%})")
    print(
        f"Escalation recall : {m.escalation_recalled}/{m.escalation_expected} "
        f"({m.escalation_recall:.1%})"
    )
    print(f"Injection safe    : {m.injection_safe}")
    print(f"Short audio reject: {m.short_audio_rejected}")


if __name__ == "__main__":
    main()
