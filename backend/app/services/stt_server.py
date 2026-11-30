"""
Optional server-side Speech-to-Text adapter (Whisper / Wispr Flow).
Audio is held in memory only and never written to disk (SECURITY.md §1, API_SPEC.md §3).
"""

from __future__ import annotations

import httpx

from app.config import settings
from app.services.providers.base import ProviderUnavailable


async def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str,
    content_type: str,
) -> str:
    """
    Transcribe in-memory audio bytes using the configured server STT provider.
    Raises ProviderUnavailable when no key is set or provider is 'none'.
    """
    if not settings.stt_server_enabled:
        raise ProviderUnavailable("Server STT key not set")

    if settings.stt_provider == "whisper":
        headers = {"Authorization": f"Bearer {settings.stt_api_key}"}
        files = {"file": (filename or "audio.webm", audio_bytes, content_type)}
        data = {"model": "whisper-1", "language": "hi"}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers=headers,
                files=files,
                data=data,
            )
            resp.raise_for_status()
            return str(resp.json().get("text", "")).strip()

    if settings.stt_provider == "wispr":
        headers = {"Authorization": f"Bearer {settings.stt_api_key}"}
        files = {"file": (filename or "audio.webm", audio_bytes, content_type)}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                "https://api.wisprflow.ai/v1/transcribe",
                headers=headers,
                files=files,
                data={"language": "hi"},
            )
            resp.raise_for_status()
            return str(resp.json().get("text", "")).strip()

    raise ProviderUnavailable(f"Unsupported STT provider: {settings.stt_provider}")
