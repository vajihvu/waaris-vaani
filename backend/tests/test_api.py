"""API integration tests using FastAPI TestClient (TESTING.md §4)."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Case
from app.services.cleanup import delete_expired_cases


def test_config_flags_false_with_no_keys(client: TestClient) -> None:
    res = client.get("/api/config")
    assert res.status_code == 200
    assert "X-Request-ID" in res.headers
    data = res.json()
    assert data["llm_enabled"] is False
    assert data["stt_server_enabled"] is False
    assert data["demo_mode"] is True
    assert len(data["samples"]) == 5


def test_create_case_requires_consent(client: TestClient) -> None:
    bad = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": False},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "CONSENT_REQUIRED"

    ok = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True},
    )
    assert ok.status_code == 201
    assert ok.json()["status"] == "CREATED"


def test_full_narration_correction_answer_confirm_documents_flow(client: TestClient) -> None:
    # 1. Create case
    c_res = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True},
    )
    case_id = c_res.json()["id"]

    # 2. Post Sample 1 transcript
    t_res = client.post(
        f"/api/cases/{case_id}/transcripts",
        json={
            "text": (
                "Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, "
                "ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain."
            ),
            "source": "sample",
        },
    )
    assert t_res.status_code == 200
    body = t_res.json()
    assert body["status"] == "REVIEWING"
    assert len(body["persons"]) == 5
    assert len(body["tree"]["nodes"]) >= 5
    assert body["readback"]["sentences_hi"][-1] == "क्या यह सही है? कुछ बदलना है?"
    version = body["version"]

    # 3. Stale version on correction -> 409 CONFLICT
    stale = client.post(
        f"/api/cases/{case_id}/corrections",
        json={"text": "Nahi, Mahesh chhota hai", "source": "typed", "expected_version": 999},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "CONFLICT"

    # 4. Valid correction
    corr = client.post(
        f"/api/cases/{case_id}/corrections",
        json={"text": "Nahi, Mahesh chhota hai", "source": "typed", "expected_version": version},
    )
    assert corr.status_code == 200
    assert len(corr.json()["applied_ops"]) == 2
    mahesh = next(p for p in corr.json()["persons"] if p["name"] == "Mahesh")
    assert mahesh["age_order"] == "younger"

    # 5. Undo works
    undo = client.post(f"/api/cases/{case_id}/undo")
    assert undo.status_code == 200
    mahesh_undo = next(p for p in undo.json()["persons"] if p["name"] == "Mahesh")
    assert mahesh_undo["age_order"] is None

    # 6. Confirm with open question -> 409 OPEN_QUESTIONS
    conf_bad = client.post(f"/api/cases/{case_id}/confirm", json={"operator_ack_flagged": True})
    assert conf_bad.status_code == 409
    assert conf_bad.json()["error"]["code"] == "OPEN_QUESTIONS"

    # 7. Answer all open questions one-by-one (API surfaces only 1 at a time).
    # Fallback parser (speaker=patni) generates questions for unnamed mother + wife.
    state = undo.json()
    while state["questions"]:
        q = state["questions"][0]
        a = client.post(
            f"/api/cases/{case_id}/answers",
            json={"question_id": q["id"], "answer": "Kamla", "source": "typed"},
        )
        assert a.status_code == 200
        state = a.json()

    # 8. Confirm without operator_ack_flagged -> 409 FLAGGED_NOT_ACKNOWLEDGED (confidence=0.6)
    conf_no_ack = client.post(
        f"/api/cases/{case_id}/confirm", json={"operator_ack_flagged": False}
    )
    assert conf_no_ack.status_code == 409
    assert conf_no_ack.json()["error"]["code"] == "FLAGGED_NOT_ACKNOWLEDGED"

    # 9. Confirm with operator_ack_flagged=True -> DOCUMENTS_READY
    conf_ok = client.post(f"/api/cases/{case_id}/confirm", json={"operator_ack_flagged": True})
    assert conf_ok.status_code == 200
    assert conf_ok.json()["status"] == "DOCUMENTS_READY"

    # 10. Fetch heirs, checklist, affidavit (json/text/html), export, metrics
    heirs = client.get(f"/api/cases/{case_id}/heirs")
    assert heirs.status_code == 200
    assert len(heirs.json()["class_i"]) >= 3  # son x2 + daughter at minimum

    checklist = client.get(f"/api/cases/{case_id}/checklist")
    assert checklist.status_code == 200
    assert len(checklist.json()["items"]) >= 6

    aff_json = client.get(f"/api/cases/{case_id}/affidavit?format=json")
    assert aff_json.status_code == 200
    assert "Ramlal" in aff_json.json()["text"]

    aff_html = client.get(f"/api/cases/{case_id}/affidavit?format=html")
    assert aff_html.status_code == 200
    assert "<html" in aff_html.text

    aff_text = client.get(f"/api/cases/{case_id}/affidavit?format=text")
    assert aff_text.status_code == 200
    assert "शपथ पत्र" in aff_text.text

    exp = client.get(f"/api/cases/{case_id}/export?redact=true")
    assert exp.status_code == 200
    assert exp.json()["id"] == case_id

    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["cases"] >= 1

    # 11. Delete case
    del_res = client.delete(f"/api/cases/{case_id}")
    assert del_res.status_code == 204
    assert client.get(f"/api/cases/{case_id}").status_code == 404


def test_escalated_case_cannot_be_confirmed(client: TestClient) -> None:
    c_res = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Shyam", "consent_given": True},
    )
    case_id = c_res.json()["id"]
    t_res = client.post(
        f"/api/cases/{case_id}/transcripts",
        json={
            "text": "Mere pati Shyam guzar gaye. Ek beta Raju hai jo god liya hua hai.",
            "source": "typed",
        },
    )
    assert t_res.status_code == 200
    assert t_res.json()["status"] == "ESCALATED"
    assert "adopted" in t_res.json()["flags"]

    conf = client.post(f"/api/cases/{case_id}/confirm", json={"operator_ack_flagged": True})
    assert conf.status_code == 409
    assert conf.json()["error"]["code"] == "ESCALATED"


def test_audio_without_key_returns_501(client: TestClient) -> None:
    c_res = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True},
    )
    case_id = c_res.json()["id"]
    res = client.post(
        f"/api/cases/{case_id}/audio",
        files={"file": ("test.webm", b"fake-audio-bytes", "audio/webm")},
    )
    assert res.status_code == 501
    assert res.json()["error"]["code"] == "STT_UNAVAILABLE"


def test_short_transcript_returns_audio_unclear(client: TestClient) -> None:
    c_res = client.post(
        "/api/cases",
        json={"speaker_relation": "patni", "deceased_name": "Ramlal", "consent_given": True},
    )
    case_id = c_res.json()["id"]
    res = client.post(
        f"/api/cases/{case_id}/transcripts",
        json={"text": "Haan ji", "source": "browser_stt"},
    )
    assert res.status_code == 200
    assert res.json()["notice"] == "AUDIO_UNCLEAR"
    assert res.json()["status"] == "NARRATING"


def test_expired_cases_deleted_by_cleanup_job(db_session: Session) -> None:
    past = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()

    db_session.add(
        Case(
            id="expired-1",
            speaker_relation="patni",
            status="CREATED",
            consent_given=True,
            expires_at=past,
        )
    )
    db_session.add(
        Case(
            id="active-1",
            speaker_relation="patni",
            status="CREATED",
            consent_given=True,
            expires_at=future,
        )
    )
    db_session.commit()

    deleted = delete_expired_cases(db_session)
    assert deleted == 1
    assert db_session.get(Case, "expired-1") is None
    assert db_session.get(Case, "active-1") is not None
