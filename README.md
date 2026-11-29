# OpportunityOps — Multi-Agent Scholarship & Internship Copilot

> Built for **DevFest Pakistan 2026 Buildathon (Theme: Agents of Change)**  
> **Live App:** https://opportunityops.web.app | **API Health:** https://opportunityops.web.app/api/health

**OpportunityOps** is a multi-agent system built on **Google ADK + Gemini (Vertex AI)**, **Firebase (Firestore & Hosting)**, and **Cloud Run** that helps Pakistani students discover verified scholarships and internships, detect scams against official sources, rank eligibility from their CV, draft self-critiqued SOPs/CV bullets, and prepare deadline & email action packages with mandatory human approval.

---

## Architecture Overview

```
                     ┌───────────────────────────┐
                     │    Root Orchestrator      │
                     │      (ADK LlmAgent)       │
                     └─────────────┬─────────────┘
       ┌───────────────────────────┼───────────────────────────┐
       ▼                           ▼                           ▼
[Discovery Flow]           [Scam Shield Flow]          [Application Flow]
  Scout ──► Verifier          Verifier (direct)         Drafter (Loop) ──► Planner
             │                                                ▲
             ▼                                                │
          Matcher ───────── (Student picks match) ────────────┘
```

### Agents
1. **Root Orchestrator (`orchestrator_agent`)**: Plans and delegates dynamically across discovery, scam checking, and drafting flows while enforcing verification & approval guardrails.
2. **Scout (`scout_agent`)**: Uses Google Search grounding to discover live scholarships and internships and extract structured deadlines, eligibility, funding, and source links.
3. **Verifier (`verifier_agent`)**: Independently inspects URLs/domains (`httpx` + Google Search cross-checks) for official domain trust (`.edu.pk`, `.gov.pk`, verified orgs), registration-fee scams, and expired deadlines. Also powers standalone **Scam Shield** checks for suspicious WhatsApp/Facebook forwards.
4. **Matcher (`matcher_agent`)**: Parses the student's CV PDF and scores fit (`0–100`) with explicit match reasons, Pakistani grading scale context, and missing document gaps.
5. **Drafter (`drafter_agent`, `LoopAgent`)**: Runs a **Writer → Critic** self-correction loop that drafts a tailored SOP, CV bullet improvements, and outreach email while blocking generic clichés or fabricated CV claims.
6. **Planner (`planner_agent`)**: Prepares Google Calendar reminders (`.ics` + deep link), email drafts, and Firestore application tracking—never sending anything without explicit student approval.

---

## Tech Stack
* **Agent Framework:** Google Agent Development Kit (`google-adk`)
* **LLM & Grounding:** Gemini on Vertex AI (`aiplatform.googleapis.com`) with Google Search Grounding
* **Backend:** Python 3.13, FastAPI, Server-Sent Events (SSE), PyMuPDF, Cloud Run
* **Database & Hosting:** Firebase Firestore (Native), Firebase Auth, Firebase Hosting
* **Frontend:** Vanilla HTML, CSS, JavaScript

---

## Quick Start (Local)

### Backend
```bash
cd backend
.venv/Scripts/activate   # or source .venv/bin/activate
cp .env.example .env
uvicorn app.main:app --reload --port 8080
```

### Frontend
Serve `frontend/` with any static server (or Firebase Hosting emulator):
```bash
python -m http.server 5500 --directory frontend
```
Then open `http://localhost:5500` (it automatically talks to `http://127.0.0.1:8080/api/...`).

---

## Frontend & UX
* **SaaS Landing Homepage (`frontend/index.html`):** Hero cockpit preview, interactive 5-agent architecture explorer, capabilities bento grid, and live Cloud Run health badge.
* **Custom Brand Emblem (`frontend/favicon.svg`):** Intertwined `oo` infinity-ribbon emblem with opportunity north-star spark and matching site favicon.
* **Glassmorphic Workspace:** Vanilla HTML, CSS, JS (`frontend/styles.css`, `frontend/app.js`) with ambient aurora atmosphere, specular frosted glass cards, cursor spotlight sheen, scroll-reveal animations, live SSE agent pipeline stepper, **Scam Shield**, **Drafter Studio**, and **Planner Approval Modal**.

## Documentation
* [Architecture & Agent Design](docs/ARCHITECTURE.md)
* [Backend API Reference](docs/API.md)
* [Setup & Deployment Guide](docs/DEPLOYMENT.md)

---

Made with ❤️ by [Abdul Hayy Khan](https://abdulhayykhan.dev/)
