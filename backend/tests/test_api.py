"""FastAPI endpoint tests using TestClient (no external network required)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["project"] == "opportunityops"
    assert "scout_agent" in body["agents"]


def test_sample_cv_endpoint():
    resp = client.get("/api/cv/sample")
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Ayesha Siddiqui"
    assert len(body["skills"]) > 0


def test_cv_upload_rejects_non_pdf():
    resp = client.post(
        "/api/cv/parse",
        files={"file": ("resume.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400


def test_approve_plan_and_tracker_crud():
    user_id = "pytest-user-1"
    payload = {
        "user_id": user_id,
        "opportunity": {
            "id": "opp-test-1",
            "title": "Fulbright Pakistan 2027",
            "organization": "USEFP",
            "category": "Scholarship",
            "deadline": "2027-02-15",
            "source_url": "https://usefpakistan.org/",
            "contact_email": "info@usefpakistan.org",
        },
        "email_subject": "Fulbright Inquiry",
        "email_body": "Dear USEFP Team, please confirm transcript attestation timeline.",
    }
    create_resp = client.post("/api/plan/approve", json=payload)
    assert create_resp.status_code == 200
    created = create_resp.json()
    assert created["approved"] is True
    assert "BEGIN:VCALENDAR" in created["ics_content"]
    app_id = created["id"]

    list_resp = client.get(f"/api/applications?user_id={user_id}")
    assert list_resp.status_code == 200
    assert any(item["id"] == app_id for item in list_resp.json())

    patch_resp = client.patch(
        f"/api/applications/{app_id}",
        json={"user_id": user_id, "status": "Submitted"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "Submitted"

    del_resp = client.delete(f"/api/applications/{app_id}?user_id={user_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
