"""LLM provider interface (AI_VOICE_DESIGN.md §7)."""

from __future__ import annotations

from typing import Any, Protocol


class ProviderUnavailable(Exception):
    """Raised when an LLM or STT provider is disabled or has no API key."""


class LLMProvider(Protocol):
    name: str

    async def complete_json(
        self,
        system: str,
        user: str,
        schema: dict[str, Any],
        timeout_s: int,
    ) -> dict[str, Any]:
        """Return parsed JSON matching `schema`."""
        ...
