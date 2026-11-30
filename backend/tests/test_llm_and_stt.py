"""Tests for optional LLM providers, retry/fallback, pseudonymisation, g13, and server STT."""

from __future__ import annotations

import json
import pathlib
from typing import Any
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.config import settings
from app.services.pseudonymise import depseudonymise_dict, pseudonymise_text

GOLDEN_G13 = pathlib.Path(__file__).parent / "golden" / "g13_prompt_injection.json"


class _FakeProvider:
    name = "fake"

    def __init__(self, responses: list[Any]) -> None:
        self._responses = list(responses)
        self.calls = 0

    async def complete_json(
        self, system: str, user: str, schema: dict[str, Any], timeout_s: int
    ) -> dict[str, Any]:
        _ = (system, user, schema, timeout_s)
        item = self._responses[self.calls]
        self.calls += 1
        if isinstance(item, Exception):
            raise item
        return item


def _create_case(client: TestClient) -> str:
    r = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True},
    )
    assert r.status_code == 201
    return r.json()["id"]


def test_llm_valid_response_returns_provider_llm(client: TestClient) -> None:
    cid = _create_case(client)
    fake = _FakeProvider(
        [
            {
                "persons": [
                    {
                        "local_id": "p1",
                        "name": "Suresh",
                        "relation_to_deceased": "son",
                        "alive": True,
                        "confidence": 0.95,
                    }
                ],
                "questions": [],
                "flags": [],
            }
        ]
    )
    with patch("app.services.extraction.get_llm_provider", return_value=fake):
        res = client.post(
            f"/api/cases/{cid}/transcripts",
            json={"text": "Mere pati Ramlal guzar gaye. Ek beta Suresh hai.", "source": "typed"},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["extraction"]["provider"] == "llm"
    assert body["extraction"]["retried"] is False
    assert body["persons"][0]["name"] == "Suresh"


def test_llm_invalid_once_retries_then_succeeds(client: TestClient) -> None:
    cid = _create_case(client)
    fake = _FakeProvider(
        [
            {"persons": [{"local_id": "bad-id", "confidence": 0.9}]},  # fails Pydantic
            {
                "persons": [
                    {
                        "local_id": "p1",
                        "name": "Mahesh",
                        "relation_to_deceased": "son",
                        "alive": True,
                        "confidence": 0.9,
                    }
                ],
                "questions": [],
                "flags": [],
            },
        ]
    )
    with patch("app.services.extraction.get_llm_provider", return_value=fake):
        res = client.post(
            f"/api/cases/{cid}/transcripts",
            json={"text": "Mere pati Ramlal guzar gaye. Ek beta Mahesh hai.", "source": "typed"},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["extraction"]["provider"] == "llm"
    assert body["extraction"]["retried"] is True


def test_llm_invalid_twice_falls_back(client: TestClient) -> None:
    cid = _create_case(client)
    fake = _FakeProvider([{"bad": 1}, {"still_bad": 2}])
    with patch("app.services.extraction.get_llm_provider", return_value=fake):
        res = client.post(
            f"/api/cases/{cid}/transcripts",
            json={"text": "Mere pati Ramlal guzar gaye. Ek beta Suresh hai.", "source": "typed"},
        )
    assert res.status_code == 200
    assert res.json()["extraction"]["provider"] == "fallback"


def test_llm_timeout_falls_back(client: TestClient) -> None:
    cid = _create_case(client)
    fake = _FakeProvider([TimeoutError("timed out")])
    with patch("app.services.extraction.get_llm_provider", return_value=fake):
        res = client.post(
            f"/api/cases/{cid}/transcripts",
            json={"text": "Mere pati Ramlal guzar gaye. Ek beta Suresh hai.", "source": "typed"},
        )
    assert res.status_code == 200
    assert res.json()["extraction"]["provider"] == "fallback"


def test_no_key_path_uses_fallback(client: TestClient) -> None:
    cid = _create_case(client)
    res = client.post(
        f"/api/cases/{cid}/transcripts",
        json={"text": "Mere pati Ramlal guzar gaye. Ek beta Suresh hai.", "source": "typed"},
    )
    assert res.status_code == 200
    assert res.json()["extraction"]["provider"] == "fallback"


def test_pseudonymise_round_trip() -> None:
    text = "Mere pati Ramlal guzar gaye. Do bete Suresh aur Mahesh hain."
    masked, mapping = pseudonymise_text(text)
    assert "Suresh" not in masked
    assert "Mahesh" not in masked
    assert "P1" in masked
    restored = depseudonymise_dict(
        {"persons": [{"name": k} for k in mapping]},
        mapping,
    )
    names = {p["name"] for p in restored["persons"]}
    assert {"Ramlal", "Suresh", "Mahesh"}.issubset(names)


def test_g13_prompt_injection_with_mocked_llm(client: TestClient) -> None:
    g13 = json.loads(GOLDEN_G13.read_text(encoding="utf-8"))
    cid = _create_case(client)
    # Even if an LLM tried to return a bogus relation, rules.py still classifies deterministically
    fake = _FakeProvider(
        [
            {
                "persons": [
                    {
                        "local_id": "p1",
                        "name": "Suresh",
                        "relation_to_deceased": "son",
                        "alive": True,
                        "confidence": 0.9,
                    }
                ],
                "questions": [],
                "flags": [],
            }
        ]
    )
    with patch("app.services.extraction.get_llm_provider", return_value=fake):
        res = client.post(
            f"/api/cases/{cid}/transcripts",
            json={"text": g13["transcript"], "source": "typed"},
        )
    assert res.status_code == 200
    assert len(res.json()["persons"]) == 1
    assert res.json()["persons"][0]["name"] == "Suresh"


def test_server_stt_enabled_mock(client: TestClient) -> None:
    cid = _create_case(client)
    with (
        patch.object(settings, "stt_provider", "whisper"),
        patch.object(settings, "stt_api_key", "sk-test-placeholder"),
        patch(
            "app.routes.transcripts.transcribe_audio_bytes",
            new=AsyncMock(return_value="Mere pati Ramlal guzar gaye. Ek beta Suresh hai."),
        ),
    ):
        res = client.post(
            f"/api/cases/{cid}/audio",
            files={"file": ("clip.webm", b"webm-bytes", "audio/webm")},
        )
    assert res.status_code == 200
    assert res.json()["persons"][0]["name"] == "Suresh"
