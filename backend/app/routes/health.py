"""
System endpoints: /api/health, /api/config, /api/metrics.

These are intentionally lightweight — no DB, no external calls.
They must respond within 100 ms even under load.
"""

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter

from app.config import settings

router = APIRouter(tags=["system"])

_DATA_DIR = pathlib.Path(__file__).parent.parent / "data"

# In-memory counters (reset on restart; a real metrics store comes in Phase 4)
_COUNTERS: dict[str, int] = {
    "cases": 0,
    "extractions": 0,
    "fallback_used": 0,
    "corrections": 0,
    "escalations": 0,
    "stt_failures": 0,
}


def _load_samples() -> list[dict[str, Any]]:
    """Load sample narrations from data/samples.json."""
    path = _DATA_DIR / "samples.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[return-value]
        except (json.JSONDecodeError, OSError):
            pass
    return []


@router.get("/health")
async def health() -> dict[str, Any]:
    """
    Health check — must respond within 100 ms.

    Returns:
        status: "ok"
        version: app version string
        time: ISO-8601 UTC timestamp
    """
    return {
        "status": "ok",
        "version": "0.1.0",
        "time": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/config")
async def config() -> dict[str, Any]:
    """
    Feature flags for the frontend.

    The frontend reads this on load to decide which UI elements to show.
    Keys are always present; missing credentials set flags to false.
    """
    return {
        "llm_enabled": settings.llm_enabled,
        "stt_server_enabled": settings.stt_server_enabled,
        "demo_mode": settings.demo_mode,
        "retention_hours": settings.retention_hours,
        "scope": {
            "religion": "hindu",
            "deceased_gender": "male",
            "will": False,
        },
        "samples": _load_samples(),
    }


@router.get("/metrics")
async def metrics() -> dict[str, Any]:
    """
    Simple JSON counters for demo dashboards.
    No PII is included.
    """
    return dict(_COUNTERS)
