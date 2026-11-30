"""OpenAI Chat Completions LLM provider (temperature=0, JSON mode)."""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.services.providers.base import ProviderUnavailable


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        if not api_key:
            raise ProviderUnavailable("OPENAI_API_KEY not set")
        self.api_key = api_key
        self.model = model

    async def complete_json(
        self,
        system: str,
        user: str,
        schema: dict[str, Any],
        timeout_s: int,
    ) -> dict[str, Any]:
        _ = schema
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        async with httpx.AsyncClient(timeout=timeout_s) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return json.loads(text)  # type: ignore[no-any-return]
