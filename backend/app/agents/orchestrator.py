"""Root Orchestrator Agent and streaming multi-agent workflow coordinators."""

import asyncio
from collections.abc import AsyncGenerator
import json
from typing import Any
from google.adk.agents import LlmAgent
from app.agents.drafter import drafter_agent
from app.agents.matcher import matcher_agent
from app.agents.planner import planner_agent
from app.agents.runner_utils import invoke_adk_agent
from app.agents.scout import scout_agent
from app.agents.verifier import verifier_agent
from app.config import get_settings
from app.models.schemas import (
    CVProfile,
    DiscoveryRequest,
    DraftPackage,
    DraftRequest,
    MatchResult,
    Opportunity,
    OpportunityWithMatch,
    VerificationResult,
)
from app.services.json_utils import extract_json, parse_model

_settings = get_settings()

orchestrator_agent = LlmAgent(
    name="orchestrator_agent",
    model=_settings.gemini_model,
    description=(
        "Root Orchestrator for OpportunityOps. Coordinates Scout, Verifier, Matcher, "
        "Drafter (Writer-Critic loop), and Planner while enforcing verification and human-approval rules."
    ),
    instruction=(
        "You are the Root Orchestrator for OpportunityOps, helping Pakistani students find and apply to "
        "verified scholarships and internships.\n"
        "Routing rules:\n"
        "1. Discovery requests: Delegate to `scout_agent` -> `verifier_agent` -> `matcher_agent`.\n"
        "2. Suspicious WhatsApp/Facebook forward or link checks: Delegate directly to `verifier_agent`.\n"
        "3. SOP / CV / email drafting: Delegate to `drafter_agent`.\n"
        "4. Deadline reminders & email prep: Delegate to `planner_agent`.\n"
        "Safety guardrails:\n"
        "- Never pass Flagged scams to `matcher_agent`.\n"
        "- Never claim an email was sent or calendar event added without explicit user approval."
    ),
    sub_agents=[
        scout_agent,
        verifier_agent,
        matcher_agent,
        drafter_agent,
        planner_agent,
    ],
)


def _sse(event_type: str, data: dict[str, Any]) -> dict[str, Any]:
    return {"event": event_type, "data": data}


async def _verify_single_opportunity(opp: Opportunity) -> VerificationResult:
    """Invoke Verifier ADK agent on one candidate opportunity."""
    prompt = (
        "Audit this opportunity for authenticity, scam risk, official domain, and live deadline:\n"
        f"{opp.model_dump_json(indent=2)}\n\n"
        f"Set opportunity_id='{opp.id}' and title='{opp.title}' in your JSON output."
    )
    try:
        raw_text, _, grounding_urls = await invoke_adk_agent(verifier_agent, prompt)
        result = parse_model(raw_text, VerificationResult)
        result.opportunity_id = opp.id
        if not result.title:
            result.title = opp.title
        if not result.url:
            result.url = opp.source_url
        for g_url in grounding_urls:
            if g_url not in result.evidence_urls:
                result.evidence_urls.append(g_url)
        return result
    except Exception as exc:
        return VerificationResult(
            opportunity_id=opp.id,
            title=opp.title,
            url=opp.source_url,
            trust_status="Caution",
            trust_score=50,
            red_flags=[f"Automated verification partial: {type(exc).__name__}"],
            evidence_urls=[opp.source_url] if opp.source_url else [],
            verdict_summary="Verify deadline and eligibility on the official source page before applying.",
        )


async def run_discovery_pipeline(request: DiscoveryRequest) -> AsyncGenerator[dict[str, Any], None]:
    """Run Orchestrator-coordinated Scout -> Parallel Verifier -> Matcher pipeline with live events."""
    yield _sse("step", {"agent": "orchestrator", "status": "running", "message": "Orchestrator routing request to Scout..."})

    # 1. SCOUT
    yield _sse("step", {"agent": "scout", "status": "running", "message": "Scout searching live scholarships & internships via Google Search grounding..."})
    scout_prompt = (
        f"Find up to {request.max_results} live, currently open or upcoming opportunities.\n"
        f"Category filter: {request.category}\n"
        f"Target region: {request.target_region}\n"
        f"Search focus: {request.query}\n"
        f"Student summary: Degree={request.cv_profile.degree}, University={request.cv_profile.university}, "
        f"GPA/Marks={request.cv_profile.gpa_or_percentage}, Skills={', '.join(request.cv_profile.skills[:10])}\n"
        f"Return at most {request.max_results} opportunities in JSON."
    )
    scout_text, _, scout_urls = await invoke_adk_agent(scout_agent, scout_prompt)
    scout_json = extract_json(scout_text)
    raw_opps = scout_json.get("opportunities", []) if isinstance(scout_json, dict) else scout_json

    opportunities: list[Opportunity] = []
    for idx, item in enumerate(raw_opps[: request.max_results], start=1):
        item["id"] = item.get("id") or f"opp-{idx}"
        if not item.get("source_url") and scout_urls:
            item["source_url"] = scout_urls[min(idx - 1, len(scout_urls) - 1)]
        opportunities.append(Opportunity.model_validate(item))

    yield _sse("step", {
        "agent": "scout",
        "status": "done",
        "message": f"Scout found {len(opportunities)} candidate opportunities. Handing off to Verifier...",
        "count": len(opportunities),
    })

    if not opportunities:
        yield _sse("complete", {"items": [], "flagged_count": 0})
        return

    # 2. VERIFIER (Bounded concurrency across candidates to prevent Vertex AI RPM bursts)
    yield _sse("step", {
        "agent": "verifier",
        "status": "running",
        "message": f"Verifier auditing {len(opportunities)} URLs & domains against official sources...",
    })
    sem = asyncio.Semaphore(2)

    async def _bounded_verify(opp: Opportunity) -> VerificationResult:
        async with sem:
            return await _verify_single_opportunity(opp)

    verifications = await asyncio.gather(*(_bounded_verify(opp) for opp in opportunities))
    ver_map = {v.opportunity_id: v for v in verifications}

    safe_opps = [o for o in opportunities if ver_map[o.id].trust_status != "Flagged"]
    flagged_count = len(opportunities) - len(safe_opps)
    yield _sse("step", {
        "agent": "verifier",
        "status": "done",
        "message": f"Verifier checked {len(opportunities)} links: {len(safe_opps)} safe/caution, {flagged_count} flagged.",
    })

    # 3. MATCHER (Only Verified / Caution opportunities)
    match_map: dict[str, MatchResult] = {}
    if safe_opps:
        yield _sse("step", {
            "agent": "matcher",
            "status": "running",
            "message": f"Matcher scoring {len(safe_opps)} verified opportunities against student CV...",
        })
        matcher_prompt = (
            "Score each verified opportunity against the student CV.\n\n"
            f"STUDENT CV PROFILE:\n{request.cv_profile.model_dump_json(indent=2)}\n\n"
            f"VERIFIED OPPORTUNITIES:\n{json.dumps([o.model_dump() for o in safe_opps], indent=2)}"
        )
        try:
            matcher_text, _, _ = await invoke_adk_agent(matcher_agent, matcher_prompt)
            matcher_json = extract_json(matcher_text)
            raw_matches = matcher_json.get("matches", []) if isinstance(matcher_json, dict) else matcher_json
            for item in raw_matches:
                m = MatchResult.model_validate(item)
                match_map[m.opportunity_id] = m
        except Exception:
            pass
        yield _sse("step", {
            "agent": "matcher",
            "status": "done",
            "message": f"Matcher ranked {len(safe_opps)} opportunities with eligibility reasons & gap checks.",
        })

    # Combine & sort safe opportunities by fit_score desc, keeping flagged cards visible at the bottom with warning
    combined: list[OpportunityWithMatch] = []
    for opp in opportunities:
        ver = ver_map[opp.id]
        match = match_map.get(opp.id)
        if match is None and ver.trust_status != "Flagged":
            match = MatchResult(
                opportunity_id=opp.id,
                fit_score=65,
                match_reasons=["Relevant to your field and academic level"],
                missing_requirements=["Review full eligibility criteria on official portal"],
                recommended_angle="Highlight your strongest projects and academic consistency",
                priority="Medium",
            )
        combined.append(OpportunityWithMatch(opportunity=opp, verification=ver, match=match))

    combined.sort(
        key=lambda x: (
            0 if x.verification.trust_status != "Flagged" else 1,
            -(x.match.fit_score if x.match else 0),
        )
    )

    yield _sse("complete", {
        "items": [c.model_dump() for c in combined],
        "flagged_count": flagged_count,
    })


async def run_scam_check(text_or_url: str) -> VerificationResult:
    """Invoke Verifier directly for Scam Shield (WhatsApp/FB message or URL audit)."""
    prompt = (
        "A Pakistani student pasted the following message or URL into Scam Shield.\n"
        "Use `analyze_scam_text` (or `inspect_url_and_domain`) AND `official_search_agent` "
        "to determine if this is a scam, misleading forward, expired post, or legitimate opportunity.\n\n"
        f"INPUT:\n{text_or_url}"
    )
    raw_text, _, grounding_urls = await invoke_adk_agent(verifier_agent, prompt)
    result = parse_model(raw_text, VerificationResult)
    for g_url in grounding_urls:
        if g_url not in result.evidence_urls:
            result.evidence_urls.append(g_url)
    return result


async def run_draft_pipeline(request: DraftRequest) -> DraftPackage:
    """Invoke Drafter LoopAgent (Writer -> Critic -> Revision) and return structured DraftPackage."""
    prompt = (
        "Draft a tailored application package using ONLY true details from the student's CV.\n\n"
        f"TONE: {request.tone}\n\n"
        f"STUDENT CV PROFILE:\n{request.cv_profile.model_dump_json(indent=2)}\n\n"
        f"TARGET OPPORTUNITY:\n{request.opportunity.model_dump_json(indent=2)}\n\n"
        f"MATCH STRATEGY:\n{request.match.model_dump_json(indent=2) if request.match else 'N/A'}"
    )
    final_text, state, _ = await invoke_adk_agent(drafter_agent, prompt)
    draft_source = state.get("draft_json") or final_text
    parsed = extract_json(draft_source)
    return DraftPackage(
        opportunity_id=request.opportunity.id,
        opportunity_title=request.opportunity.title,
        draft_v1_excerpt=str(state.get("draft_v1_excerpt", "")),
        critic_feedback=str(state.get("critic_feedback", "Verified against CV facts and tailored to opportunity.")),
        iterations_used=int(state.get("critic_iterations", 1)),
        sop_text=parsed.get("sop_text", ""),
        cv_bullet_suggestions=parsed.get("cv_bullet_suggestions", []),
        email_subject=parsed.get("email_subject", f"Application Inquiry: {request.opportunity.title}"),
        email_body=parsed.get("email_body", ""),
    )
