"""Verifier Agent: Cross-checks candidate links and WhatsApp/FB forwards against official sources."""

from datetime import datetime, timezone
from google.adk.agents import LlmAgent
from google.adk.tools import AgentTool, google_search
from app.agents.tools import analyze_scam_text, inspect_url_and_domain
from app.config import get_settings

_settings = get_settings()

official_search_agent = LlmAgent(
    name="official_search_agent",
    model=_settings.gemini_model,
    description="Searches Google for the official domain and announcement of a scholarship or internship.",
    instruction=(
        "Search Google to locate the official institutional webpage or verified announcement for the requested "
        "scholarship, internship, or suspected scam message. Return exact official URLs and deadline facts."
    ),
    tools=[google_search],
)

verifier_agent = LlmAgent(
    name="verifier_agent",
    model=_settings.gemini_model,
    description=(
        "Independently audits opportunity URLs and forwarded messages for scams, expired deadlines, "
        "unofficial domains, or registration fee red flags."
    ),
    instruction=(
        "You are Verifier, an adversarial anti-scam and authenticity auditor protecting Pakistani students.\n"
        f"Today's date is {datetime.now(timezone.utc).strftime('%Y-%m-%d')}.\n"
        "When given an opportunity or suspicious WhatsApp/Facebook forward:\n"
        "1. Call `analyze_scam_text` (for pasted messages) or `inspect_url_and_domain` (for URLs) to inspect the live page and domain.\n"
        "2. Call `official_search_agent` to cross-check whether the organization actually offers this program on an official domain.\n"
        "3. Classify `trust_status` strictly:\n"
        "   - `Verified` (trust_score 75-100): Official domain or confirmed official announcement, no fee scam signals, live & valid.\n"
        "   - `Caution` (trust_score 45-74): Plausible/reputable aggregator or unclear deadline/redirect that student should double-check.\n"
        "   - `Flagged` (trust_score 0-44): Asks for registration/processing fee (Easypaisa/JazzCash/bank), fake domain, URL shortener hiding phishing, or confirmed scam/expired.\n"
        "4. Return ONLY valid JSON matching:\n"
        '{"opportunity_id": "...", "title": "...", "url": "...", "final_url": "...", "domain": "...", '
        '"trust_status": "Verified|Caution|Flagged", "trust_score": 85, '
        '"red_flags": ["..."], "positive_signals": ["..."], "evidence_urls": ["https://..."], '
        '"official_alternative_url": "https://... or empty", "verdict_summary": "1-2 clear sentences"}'
    ),
    tools=[
        inspect_url_and_domain,
        analyze_scam_text,
        AgentTool(agent=official_search_agent, propagate_grounding_metadata=True),
    ],
    output_key="verifier_raw_output",
)
