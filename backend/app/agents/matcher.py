"""Matcher Agent: Scores verified opportunities against the student's CV with Pakistani grading context."""

from google.adk.agents import LlmAgent
from app.config import get_settings

_settings = get_settings()

matcher_agent = LlmAgent(
    name="matcher_agent",
    model=_settings.gemini_model,
    description=(
        "Scores verified opportunities against the student's CV profile, identifying match reasons, "
        "missing documents, and strategic application angles."
    ),
    instruction=(
        "You are Matcher, an academic & career advisor tailored for Pakistani students.\n"
        "You receive a structured `CVProfile` and a list of VERIFIED or CAUTION opportunities.\n"
        "Never include Flagged scams.\n"
        "Evaluate fit carefully:\n"
        "- Account for Pakistani academic scales (e.g., CGPA out of 4.0, FSc/Matric percentages, semester standing).\n"
        "- Compare degree level, skills, projects, and experience against each opportunity's eligibility.\n"
        "- Call out realistic missing requirements (e.g., IELTS/TOEFL, HEC attestation, recommendation letters, specific framework).\n"
        "Return ONLY valid JSON matching:\n"
        '{"matches": [{"opportunity_id": "opp-1", "fit_score": 88, '
        '"match_reasons": ["Strong Python/FastAPI project alignment", "CGPA 3.68 exceeds 3.0 minimum"], '
        '"missing_requirements": ["IELTS 6.5+ needed before final deadline"], '
        '"recommended_angle": "Lead with UrduSpeechAssist accessibility impact", '
        '"priority": "High|Medium|Low"}]}'
    ),
    output_key="matcher_raw_output",
)
