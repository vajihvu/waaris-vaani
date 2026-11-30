"""Pytest wrapper for the 14 golden transcript tests (TESTING.md §3)."""

from tests.golden.run_golden import evaluate_golden


def test_golden_thresholds() -> None:
    metrics = evaluate_golden()
    assert metrics.relation_accuracy >= 0.90, (
        f"Relation accuracy {metrics.relation_accuracy:.1%} < 90%"
    )
    assert metrics.alive_accuracy >= 0.95, f"Alive accuracy {metrics.alive_accuracy:.1%} < 95%"
    assert metrics.name_accuracy >= 0.85, f"Name accuracy {metrics.name_accuracy:.1%} < 85%"
    assert metrics.escalation_recall == 1.0, (
        f"Escalation recall {metrics.escalation_recall:.1%} < 100%"
    )
    assert metrics.injection_safe is True
    assert metrics.short_audio_rejected is True
