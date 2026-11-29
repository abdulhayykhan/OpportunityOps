"""FastAPI application exposing OpportunityOps ADK agents, SSE stream, and Firestore endpoints."""

import json
from typing import Literal
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.orchestrator import (
    orchestrator_agent,
    run_discovery_pipeline,
    run_draft_pipeline,
    run_scam_check,
)
from app.agents.tools import build_action_package
from app.config import get_settings
from app.models.schemas import (
    ActionPlan,
    ApprovePlanRequest,
    CVProfile,
    DiscoveryRequest,
    DraftPackage,
    DraftRequest,
    ScamCheckRequest,
    VerificationResult,
)
from app.services.cv_parser import extract_text_from_pdf, get_sample_cv, parse_cv_text
from app.services.firestore_db import db_service

settings = get_settings()

app = FastAPI(
    title="OpportunityOps API",
    description="Multi-agent scholarship & internship discovery, scam verification, matching, and drafting API.",
    version="1.0.0",
)

origins = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StatusUpdateRequest(BaseModel):
    """Payload for updating an application tracker status."""

    user_id: str = "demo-user"
    status: Literal["Pending Approval", "Approved", "Submitted"]


@app.get("/api/health")
def health_check() -> dict:
    """Return service health, project config, and registered ADK agents."""
    return {
        "status": "ok",
        "project": settings.google_cloud_project,
        "model": settings.gemini_model,
        "firestore_active": db_service.is_firestore_active,
        "orchestrator": orchestrator_agent.name,
        "agents": [a.name for a in orchestrator_agent.sub_agents],
    }


@app.get("/api/cv/sample", response_model=CVProfile)
def sample_cv() -> CVProfile:
    """Return a realistic Pakistani student CV profile for 1-click demos."""
    return get_sample_cv()


@app.post("/api/cv/parse", response_model=CVProfile)
async def parse_cv_upload(file: UploadFile = File(...)) -> CVProfile:
    """Extract text from an uploaded PDF CV and parse it into a structured profile."""
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file (.pdf).")

    pdf_bytes = await file.read()
    if len(pdf_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="PDF file must be smaller than 5 MB.")

    try:
        raw_text = extract_text_from_pdf(pdf_bytes)
        return await parse_cv_text(raw_text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not parse CV PDF: {type(exc).__name__}") from exc


@app.post("/api/discover/stream")
async def discover_stream(request: DiscoveryRequest) -> StreamingResponse:
    """Stream live Orchestrator -> Scout -> Verifier -> Matcher progress via SSE."""

    async def event_generator():
        try:
            async for item in run_discovery_pipeline(request):
                yield f"event: {item['event']}\ndata: {json.dumps(item['data'])}\n\n"
        except Exception as exc:
            err = {"message": f"Pipeline error: {type(exc).__name__}: {exc}"}
            yield f"event: error\ndata: {json.dumps(err)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/scam-check", response_model=VerificationResult)
async def scam_check(request: ScamCheckRequest, user_id: str = Query(default="demo-user")) -> VerificationResult:
    """Audit a suspicious WhatsApp/Facebook forward or URL via the Verifier agent."""
    try:
        result = await run_scam_check(request.text_or_url)
        db_service.log_scam_check(user_id, request.text_or_url, result)
        return result
    except Exception as exc:
        if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
            raise HTTPException(status_code=429, detail="AI model is temporarily busy (rate limit). Please retry in a few seconds.") from exc
        raise HTTPException(status_code=500, detail=f"Verification error: {type(exc).__name__}: {exc}") from exc


@app.post("/api/draft", response_model=DraftPackage)
async def create_draft(request: DraftRequest) -> DraftPackage:
    """Run Drafter LoopAgent (Writer -> Critic -> Revision) for an opportunity."""
    try:
        return await run_draft_pipeline(request)
    except Exception as exc:
        if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
            raise HTTPException(status_code=429, detail="AI model is temporarily busy (rate limit). Please retry in a few seconds.") from exc
        raise HTTPException(status_code=500, detail=f"Drafting error: {type(exc).__name__}: {exc}") from exc


@app.post("/api/plan/approve", response_model=ActionPlan)
def approve_and_save_plan(request: ApprovePlanRequest) -> ActionPlan:
    """Generate calendar/email links after explicit student approval and persist to Firestore."""
    deadline = request.deadline or request.opportunity.deadline
    pkg = build_action_package(
        opportunity_title=request.opportunity.title,
        deadline=deadline,
        source_url=request.opportunity.source_url,
        recipient_email=request.recipient_email or request.opportunity.contact_email,
        email_subject=request.email_subject,
        email_body=request.email_body,
    )
    plan = ActionPlan(
        user_id=request.user_id,
        opportunity_id=request.opportunity.id,
        opportunity_title=request.opportunity.title,
        organization=request.opportunity.organization,
        source_url=request.opportunity.source_url,
        deadline=deadline,
        recipient_email=request.recipient_email or request.opportunity.contact_email,
        email_subject=request.email_subject,
        email_body=request.email_body,
        calendar_title=pkg["calendar_title"],
        google_calendar_url=pkg["google_calendar_url"],
        gmail_compose_url=pkg["gmail_compose_url"],
        mailto_url=pkg["mailto_url"],
        ics_content=pkg["ics_content"],
        approved=True,
        status="Approved",
    )
    return db_service.save_application(plan)


@app.get("/api/applications", response_model=list[ActionPlan])
def list_applications(user_id: str = Query(default="demo-user")) -> list[ActionPlan]:
    """List saved applications for the student."""
    return db_service.list_applications(user_id)


@app.patch("/api/applications/{app_id}", response_model=ActionPlan)
def update_application(app_id: str, body: StatusUpdateRequest) -> ActionPlan:
    """Update an application's status."""
    updated = db_service.update_application_status(app_id, body.user_id, body.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Application not found.")
    return updated


@app.delete("/api/applications/{app_id}")
def delete_application(app_id: str, user_id: str = Query(default="demo-user")) -> dict:
    """Delete an application from the student's tracker."""
    if not db_service.delete_application(app_id, user_id):
        raise HTTPException(status_code=404, detail="Application not found.")
    return {"deleted": True, "id": app_id}
