"""Scout Agent: Discovers live scholarships and internships via Google Search grounding."""

from datetime import datetime, timezone
from google.adk.agents import LlmAgent
from google.adk.tools import google_search
from app.config import get_settings

_settings = get_settings()

scout_agent = LlmAgent(
    name="scout_agent",
    model=_settings.gemini_model,
    description=(
        "Searches live web sources using Google Search grounding to discover current "
        "scholarships, fellowships, and internships relevant to Pakistani students."
    ),
    instruction=(
        "You are Scout, an expert opportunity discovery agent for Pakistani students.\n"
        f"Today's date is {datetime.now(timezone.utc).strftime('%Y-%m-%d')}.\n"
        "ALWAYS use the `google_search` tool to find real, currently active or upcoming opportunities "
        "(e.g., HEC, PEEF, Fulbright/USEFP, DAAD, Erasmus Mundus, Chevening, local Pakistani tech internships, "
        "remote global internships).\n"
        "Rules:\n"
        "1. Never invent URLs or deadlines. Every `source_url` must come from your Google Search results.\n"
        "2. Prefer official university, government (.gov.pk / .edu.pk), or organization portals over random blogs.\n"
        "3. Return ONLY valid JSON matching this schema:\n"
        '{"opportunities": [{"id": "opp-1", "title": "...", "organization": "...", '
        '"category": "Scholarship|Internship|Fellowship", "deadline": "YYYY-MM-DD or clear text", '
        '"eligibility": "...", "funding": "...", "location": "...", '
        '"source_url": "https://...", "contact_email": "", "summary": "..."}]}'
    ),
    tools=[google_search],
    output_key="scout_raw_output",
)
