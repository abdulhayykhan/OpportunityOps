"""Unit tests for OpportunityOps schemas, tools, action links, and ADK agent graph."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agents.orchestrator import orchestrator_agent
from app.agents.tools import analyze_scam_text, build_action_package, inspect_url_and_domain
from app.services.action_links import build_ics_content, parse_deadline_date
from app.services.cv_parser import get_sample_cv
from app.services.json_utils import extract_json


def test_orchestrator_sub_agents_graph():
    names = [agent.name for agent in orchestrator_agent.sub_agents]
    assert names == [
        "scout_agent",
        "verifier_agent",
        "matcher_agent",
        "drafter_agent",
        "planner_agent",
    ]


def test_scam_text_flags_easypaisa_and_whatsapp():
    msg = (
        "URGENT HEC Scholarship 2026! Guaranteed scholarship. "
        "Send Rs 1500 registration fee via EasyPaisa to +923001234567 on WhatsApp. "
        "Apply at http://hec-scholarship-pk.blogspot.com/apply"
    )
    report = analyze_scam_text(msg)
    joined = " ".join(report["message_red_flags"]).lower()
    assert "easypaisa" in joined
    assert "registration fee" in joined
    assert "whatsapp" in joined


def test_inspect_url_blocks_ssrf_localhost():
    result = inspect_url_and_domain("http://127.0.0.1:8080/admin")
    assert result["reachable"] is False
    assert any("blocked" in flag.lower() for flag in result["red_flags"])


def test_action_package_and_ics_generation():
    due = parse_deadline_date("15 December 2026")
    assert due.isoformat() == "2026-12-15"

    pkg = build_action_package(
        opportunity_title="DAAD EPOS 2026",
        deadline="2026-12-15",
        source_url="https://www.daad.de/en/",
        recipient_email="admissions@daad.de",
        email_subject="Inquiry: DAAD EPOS",
        email_body="Dear Admissions Team,\nI am applying from Pakistan.",
    )
    assert "BEGIN:VCALENDAR" in pkg["ics_content"]
    assert "TRIGGER:-P7D" in pkg["ics_content"]
    assert "calendar.google.com/calendar/render" in pkg["google_calendar_url"]
    assert "mail.google.com/mail" in pkg["gmail_compose_url"]
    assert pkg["mailto_url"].startswith("mailto:")


def test_extract_json_handles_fenced_blocks():
    raw = 'Here is the result:\n```json\n{"status": "ok", "score": 92}\n```'
    parsed = extract_json(raw)
    assert parsed == {"status": "ok", "score": 92}


def test_sample_cv_has_pakistan_context():
    cv = get_sample_cv()
    assert cv.name
    assert "FAST-NUCES" in cv.university
    assert len(cv.projects) >= 2
