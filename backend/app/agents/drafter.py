"""Drafter Agent: Writer-Critic LoopAgent that drafts and self-audits tailored SOPs & CV bullets."""

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import ToolContext, exit_loop
from app.config import get_settings

_settings = get_settings()


def save_critic_review(
    approved: bool,
    feedback: str,
    draft_v1_excerpt: str,
    tool_context: ToolContext,
) -> dict:
    """Persist critic audit notes in ADK session state and exit loop when approved."""
    iterations = int(tool_context.state.get("critic_iterations", 0)) + 1
    tool_context.state["critic_iterations"] = iterations
    if "draft_v1_excerpt" not in tool_context.state and draft_v1_excerpt:
        tool_context.state["draft_v1_excerpt"] = draft_v1_excerpt
    tool_context.state["critic_feedback"] = feedback
    tool_context.state["draft_approved"] = approved
    if approved:
        exit_loop(tool_context)
    return {"iterations": iterations, "approved": approved, "feedback": feedback}


sop_writer_agent = LlmAgent(
    name="sop_writer_agent",
    model=_settings.gemini_model,
    description="Drafts a tailored Statement of Purpose, CV bullet improvements, and email using real CV facts.",
    instruction=(
        "You are an expert academic & career writer for Pakistani students.\n"
        "Read the student's CVProfile, target Opportunity, Match analysis, requested tone, and any previous "
        "`critic_feedback` in session state.\n"
        "Strict rules:\n"
        "1. ONLY reference projects, GPAs, skills, degrees, and experiences actually present in the CV.\n"
        "2. Never fabricate metrics, publications, awards, or work experience.\n"
        "3. Avoid empty clichés ('since childhood', 'passionate about changing the world', 'esteemed institution').\n"
        "4. Connect concrete CV evidence directly to the opportunity's eligibility and recommended angle.\n"
        "5. If `critic_feedback` exists in state, fix EVERY point raised.\n"
        "Return ONLY valid JSON matching:\n"
        '{"sop_text": "3-4 crisp paragraphs (280-400 words)", '
        '"cv_bullet_suggestions": ["tailored bullet 1", "tailored bullet 2", "tailored bullet 3"], '
        '"email_subject": "...", '
        '"email_body": "concise professional inquiry/application cover email"}'
    ),
    output_key="draft_json",
)

sop_critic_agent = LlmAgent(
    name="sop_critic_agent",
    model=_settings.gemini_model,
    description="Audits the drafted SOP and email for generic clichés or fabricated CV claims.",
    instruction=(
        "You are a strict Admissions & Hiring Critic auditing the draft in `{draft_json}` against the student's CV.\n"
        "Check for:\n"
        "1. Factuality: Are any skills, grades, roles, or projects invented beyond the provided CV?\n"
        "2. Specificity: Does the SOP cite concrete projects/metrics from the CV and connect them to the specific opportunity?\n"
        "3. Clichés: Reject generic filler openings or vague buzzwords.\n"
        "4. Completeness: Are sop_text, 3 cv_bullet_suggestions, email_subject, and email_body all present and sharp?\n\n"
        "Always call `save_critic_review`:\n"
        "- Pass `draft_v1_excerpt` as the first 220 characters of the current `sop_text`.\n"
        "- On your first review, if you spot ANY cliché, weak transition, or missed CV alignment, set `approved=False` "
        "with concrete, actionable `feedback` so the writer revises.\n"
        "- Once the draft is factual, specific, and strong (or if issues are fully resolved), call `save_critic_review` with `approved=True`."
    ),
    tools=[save_critic_review],
    output_key="critic_raw_output",
)

drafter_agent = LoopAgent(
    name="drafter_agent",
    description="Writer-Critic loop that produces a fact-checked, tailored SOP, CV bullets, and email.",
    sub_agents=[sop_writer_agent, sop_critic_agent],
    max_iterations=2,
)
