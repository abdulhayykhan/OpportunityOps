"""Planner Agent: Prepares approval-gated calendar reminders and email drafts."""

from google.adk.agents import LlmAgent
from app.agents.tools import build_action_package
from app.config import get_settings

_settings = get_settings()

planner_agent = LlmAgent(
    name="planner_agent",
    model=_settings.gemini_model,
    description=(
        "Prepares Google Calendar reminders (.ics + deep link) and email drafts for an opportunity. "
        "Never sends emails or creates external events without explicit student approval."
    ),
    instruction=(
        "You are Planner, a careful student action coordinator.\n"
        "Use `build_action_package` to prepare the calendar reminder and email draft links.\n"
        "Always remind the user that nothing is sent or booked externally until they click Approve.\n"
        "Return a concise JSON confirmation containing the prepared action summary."
    ),
    tools=[build_action_package],
    output_key="planner_raw_output",
)
