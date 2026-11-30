"""Security tests: headers, rate limiting, and zero-PII JSON logging (SECURITY.md)."""

import io
import logging

from fastapi.testclient import TestClient

from app.security import rate_limiter


def test_security_headers_present(client: TestClient) -> None:
    rate_limiter.reset()
    res = client.get("/api/health")
    assert res.status_code == 200
    assert "default-src 'self'" in res.headers["Content-Security-Policy"]
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["Referrer-Policy"] == "no-referrer"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Permissions-Policy"] == "microphone=(self)"


def test_rate_limit_on_create_case(client: TestClient) -> None:
    rate_limiter.reset()
    payload = {"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True}
    for _ in range(10):
        r = client.post("/api/cases", json=payload)
        assert r.status_code == 201

    limited = client.post("/api/cases", json=payload)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert "Retry-After" in limited.headers
    rate_limiter.reset()


def test_logs_contain_no_names_or_transcripts(client: TestClient) -> None:
    rate_limiter.reset()
    buf = io.StringIO()
    handler = logging.StreamHandler(buf)
    logger = logging.getLogger("waaris.access")
    logger.addHandler(handler)
    try:
        c = client.post(
            "/api/cases",
            json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True},
        )
        cid = c.json()["id"]
        client.post(
            f"/api/cases/{cid}/transcripts",
            json={
                "text": (
                    "Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, "
                    "ek beti Geeta, uski shaadi Kanpur mein hui."
                ),
                "source": "typed",
            },
        )
    finally:
        logger.removeHandler(handler)

    logs = buf.getvalue()
    assert "request_id" in logs
    for forbidden in ("Ramlal", "Suresh", "Mahesh", "Geeta", "Kanpur", "guzar"):
        assert forbidden not in logs
