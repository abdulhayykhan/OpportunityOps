"""Shared Google ADK Runner utilities for executing agents and capturing outputs."""

import uuid
from google.adk.agents import BaseAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from app.config import get_settings


APP_NAME = "opportunityops"


async def invoke_adk_agent(
    agent: BaseAgent,
    prompt: str,
    initial_state: dict | None = None,
    user_id: str = "student",
) -> tuple[str, dict, list[str]]:
    """Run an ADK agent with an isolated session and return (final_text, state, grounding_urls)."""
    get_settings()
    session_service = InMemorySessionService()
    session_id = str(uuid.uuid4())
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id,
        state=initial_state or {},
    )

    runner = Runner(agent=agent, app_name=APP_NAME, session_service=session_service)
    content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])

    final_texts: list[str] = []
    grounding_urls: list[str] = []

    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        gm = getattr(event, "grounding_metadata", None)
        if gm and getattr(gm, "grounding_chunks", None):
            for chunk in gm.grounding_chunks:
                web = getattr(chunk, "web", None)
                if web and getattr(web, "uri", None):
                    grounding_urls.append(web.uri)

        if event.is_final_response() and event.content and event.content.parts:
            part_text = "".join(part.text for part in event.content.parts if getattr(part, "text", None))
            if part_text:
                final_texts.append(part_text)

    updated_session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    final_state = dict(updated_session.state) if updated_session else {}
    dedup_urls = list(dict.fromkeys(grounding_urls))
    return ("\n".join(final_texts).strip(), final_state, dedup_urls)
