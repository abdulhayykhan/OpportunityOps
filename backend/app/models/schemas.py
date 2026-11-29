"""Pydantic schemas shared across agents, API routes, and Firestore storage."""

from typing import Literal
from pydantic import BaseModel, Field


class CVProfile(BaseModel):
    """Structured student profile extracted from an uploaded CV."""

    name: str = ""
    email: str = ""
    location: str = "Pakistan"
    degree: str = ""
    university: str = ""
    gpa_or_percentage: str = ""
    semester_or_year: str = ""
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    experiences: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    target_roles: list[str] = Field(default_factory=list)
    raw_text: str = ""


class Opportunity(BaseModel):
    """Discovered scholarship or internship record."""

    id: str = ""
    title: str
    organization: str
    category: Literal["Scholarship", "Internship", "Fellowship"] = "Scholarship"
    deadline: str = "Check official page"
    eligibility: str = ""
    funding: str = ""
    location: str = ""
    source_url: str
    contact_email: str = ""
    summary: str = ""


class VerificationResult(BaseModel):
    """Official-source verification and scam risk audit."""

    opportunity_id: str = ""
    title: str = ""
    url: str = ""
    final_url: str = ""
    domain: str = ""
    trust_status: Literal["Verified", "Caution", "Flagged"] = "Caution"
    trust_score: int = Field(default=50, ge=0, le=100)
    red_flags: list[str] = Field(default_factory=list)
    positive_signals: list[str] = Field(default_factory=list)
    evidence_urls: list[str] = Field(default_factory=list)
    official_alternative_url: str = ""
    verdict_summary: str = ""


class MatchResult(BaseModel):
    """Student CV fit score and gap analysis for a verified opportunity."""

    opportunity_id: str
    fit_score: int = Field(ge=0, le=100)
    match_reasons: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
    recommended_angle: str = ""
    priority: Literal["High", "Medium", "Low"] = "Medium"


class OpportunityWithMatch(BaseModel):
    """Combined card payload delivered to the frontend."""

    opportunity: Opportunity
    verification: VerificationResult
    match: MatchResult | None = None


class DraftPackage(BaseModel):
    """Tailored application draft produced by the Writer-Critic LoopAgent."""

    opportunity_id: str
    opportunity_title: str
    draft_v1_excerpt: str = ""
    critic_feedback: str = ""
    iterations_used: int = 1
    sop_text: str
    cv_bullet_suggestions: list[str] = Field(default_factory=list)
    email_subject: str
    email_body: str


class ActionPlan(BaseModel):
    """Approval-gated calendar and email package."""

    id: str = ""
    user_id: str = "demo-user"
    opportunity_id: str
    opportunity_title: str
    organization: str = ""
    source_url: str = ""
    deadline: str = ""
    recipient_email: str = ""
    email_subject: str
    email_body: str
    calendar_title: str
    google_calendar_url: str
    gmail_compose_url: str
    mailto_url: str
    ics_content: str
    approved: bool = False
    status: Literal["Pending Approval", "Approved", "Submitted"] = "Pending Approval"
    created_at: str = ""


class DiscoveryRequest(BaseModel):
    """Request payload for running the discovery -> verification -> matching pipeline."""

    cv_profile: CVProfile
    query: str = "fully funded scholarships and software internships for Pakistani students 2026 2027"
    category: Literal["All", "Scholarship", "Internship", "Fellowship"] = "All"
    target_region: str = "Pakistan & International"
    max_results: int = Field(default=4, ge=1, le=6)


class ScamCheckRequest(BaseModel):
    """Request payload for standalone Scam Shield checks."""

    text_or_url: str = Field(min_length=5)


class DraftRequest(BaseModel):
    """Request payload for running the Writer-Critic Drafter loop."""

    cv_profile: CVProfile
    opportunity: Opportunity
    match: MatchResult | None = None
    tone: Literal["Academic & Formal", "Concise & Impactful", "Startup / Technical"] = "Academic & Formal"


class ApprovePlanRequest(BaseModel):
    """Request payload when a student approves and saves an action package."""

    user_id: str = "demo-user"
    opportunity: Opportunity
    recipient_email: str = ""
    email_subject: str
    email_body: str
    deadline: str = ""
    sop_text: str = ""
