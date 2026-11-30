"""Default no-key LLM provider — always raises ProviderUnavailable."""

from __future__ import annotations

from typing import Any

from app.services.providers.base import ProviderUnavailable


class NoneProvider:
    name = "none"

    async def complete_json(
        self,
        system: str,
        user: str,
        schema: dict[str, Any],
        timeout_s: int,
    ) -> dict[str, Any]:
        raise ProviderUnavailable("No LLM provider configured")
