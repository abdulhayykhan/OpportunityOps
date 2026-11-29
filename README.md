<div align="center">

<img src="frontend/favicon.svg" width="82" height="82" alt="OpportunityOps Logo" />

# OpportunityOps

**Multi-Agent Scholarship &amp; Internship Copilot for Pakistani Students**

*Find verified opportunities, expose WhatsApp &amp; registration-fee scams, match eligibility from your CV, and draft critic-audited SOPs — coordinated by Google ADK + Gemini.*

[![Live App](https://img.shields.io/badge/Live_App-opportunityops.web.app-10b981?style=for-the-badge&logo=firebase&logoColor=white)](https://opportunityops.web.app)
[![Backend API](https://img.shields.io/badge/Cloud_Run-API_Live-3b82f6?style=for-the-badge&logo=googlecloud&logoColor=white)](https://opportunityops-api-1092790693842.us-central1.run.app/api/health)
[![Google ADK](https://img.shields.io/badge/Google_ADK-2.15.1-22d3ee?style=for-the-badge&logo=google&logoColor=white)](https://google.github.io/adk-docs/)
[![Gemini](https://img.shields.io/badge/Gemini-3_Flash_%28Vertex_AI%29-6366f1?style=for-the-badge&logo=googlegemini&logoColor=white)](https://cloud.google.com/vertex-ai)
[![Tests](https://img.shields.io/badge/Tests-10_Passing-10b981?style=for-the-badge&logo=pytest&logoColor=white)](#testing--verification)

<p>
  <a href="https://opportunityops.web.app">Live Web App</a> •
  <a href="#-the-problem--our-agentic-solution">Why OpportunityOps</a> •
  <a href="#-multi-agent-architecture">Architecture</a> •
  <a href="#-core-workflows">Workflows</a> •
  <a href="#-quick-start-local-development">Quick Start</a> •
  <a href="#-deployment-cloud-run--firebase">Deployment</a> •
  <a href="docs/API.md">API Docs</a>
</p>

> Built for **DevFest Pakistan 2026 Buildathon — Theme: Agents of Change**

</div>

---

## 🎯 The Problem & Our Agentic Solution

Pakistani students routinely miss high-impact scholarships and internships—or lose money to fraud—because the entire process today is manual, fragmented, and risky.

| Pain Point Today | How OpportunityOps Solves It with Agents |
| :--- | :--- |
| **Scattered Deadlines** across HEC, PEEF, Fulbright, DAAD, Erasmus, and tech portals | **Scout Agent** uses **Vertex AI Google Search Grounding** to discover live programs and extract structured deadlines, eligibility, and official links. |
| **WhatsApp &amp; Fee Scams** demanding Rs. 1,500–2,000 via EasyPaisa/JazzCash on fake `.blogspot` sites | **Verifier Agent (Scam Shield)** audits HTTP redirects, checks `.gov.pk`/`.edu.pk` trust signals, scans payment/WhatsApp traps, and cross-checks official domains. |
| **Grading &amp; Eligibility Confusion** (CGPA/4.0 vs. FSc %, IELTS, HEC attestation) | **Matcher Agent** parses PDF CVs via **PyMuPDF + Gemini** with Pakistani academic scale awareness and surfaces concrete match reasons and missing docs. |
| **Generic Rejected SOPs** &amp; hallucinated AI essays | **Drafter (`LoopAgent`)** pairs a **Writer** and an adversarial **Critic** that blocks clichés and invented skills, showing the self-correction log alongside the final draft. |
| **Missed Deadlines &amp; Unverified Outreach** | **Planner Agent** generates RFC-5545 `.ics` reminders (7-day &amp; 2-day alerts), Google Calendar links, Gmail drafts, and Firestore tracker records **only after explicit approval**. |

---

## 🧠 Multi-Agent Architecture

OpportunityOps is powered by a **Root Orchestrator** in **Google ADK (`google-adk`)** that routes dynamically across three intents—**Discovery &amp; Matching**, **Standalone Scam Shield**, and **Application Drafting &amp; Planning**—while enforcing verification and human-approval guardrails.

```mermaid
flowchart TD
    User(["Student / Judge Input"]) --> Orch["Root Orchestrator<br/>(ADK LlmAgent)"]

    Orch -->|"1. Discover and Match"| Scout["Scout Agent<br/>(google_search Grounding)"]
    Scout -->|"Candidate URLs"| Verifier["Verifier Agent<br/>(Bounded Parallel Audit)"]
    Verifier -->|"Flagged Scams Blocked"| Blocked(["Blocked from Drafting"])
    Verifier -->|"Verified / Caution"| Matcher["Matcher Agent<br/>(CV Fit and Gap Scoring)"]

    Orch -->|"2. Suspicious WhatsApp / URL"| Verifier

    Matcher -->|"Student Picks Match"| Drafter
    Orch -->|"3. Draft Application"| Drafter["Drafter LoopAgent<br/>(Writer-Critic max 2 passes)"]
    Drafter -->|"Critic Approved + Revision Log"| Planner["Planner Agent<br/>(Human Approval Gate)"]
    Planner -->|"After Explicit Approval"| Outputs[".ics 7d/2d Alerts + Google Calendar<br/>Gmail / mailto Draft + Firestore Tracker"]
```

### Agent Roster

| Agent | ADK Type | Tools &amp; Grounding | Core Responsibility |
| :--- | :--- | :--- | :--- |
| **`orchestrator_agent`** | `LlmAgent` | Sub-agent delegation (`Scout`, `Verifier`, `Matcher`, `Drafter`, `Planner`) | Plans and routes user flows; prevents `Flagged` scams from reaching `Matcher` and enforces human approval before external actions. |
| **`scout_agent`** | `LlmAgent` | `google_search` (Vertex AI Grounding) | Discovers active 2026/2027 scholarships, fellowships, and internships; returns structured JSON (`deadline`, `eligibility`, `funding`, `source_url`). |
| **`verifier_agent`** | `LlmAgent` | `inspect_url_and_domain`, `analyze_scam_text`, `AgentTool(official_search_agent)` | Performs live HTTP/domain audits (`httpx` + `BeautifulSoup`), detects EasyPaisa/JazzCash/WhatsApp fee scams, and classifies `Verified` / `Caution` / `Flagged` (`0–100`). |
| **`matcher_agent`** | `LlmAgent` | Structured `CVProfile` (PyMuPDF + Gemini) | Scores verified opportunities (`0–100`) with match reasons, Pakistani grading context, missing requirements, and recommended SOP angle. |
| **`drafter_agent`** | `LoopAgent` | `sop_writer_agent` + `sop_critic_agent` (`save_critic_review`, `exit_loop`) | Iteratively drafts and audits SOPs, 3 CV bullet improvements, and outreach emails (`max_iterations=2`) with zero fabricated claims. |
| **`planner_agent`** | `LlmAgent` | `build_action_package` | Generates `.ics` calendar files, Google Calendar deep links, and `Gmail`/`mailto:` drafts; persists approved items to Firestore. |

---

## ✨ Core Workflows

### 1. Discover &amp; Match (Live SSE Pipeline)
* Upload any PDF CV (or click **Load Sample PK CV** for an instant Pakistani CS student profile).
* Watch the **Live Agent Pipeline Stepper** stream real-time Server-Sent Events (`Orchestrator` → `Scout` → `Verifier` → `Matcher`).
* Inspect ranked cards featuring **Trust Badges**, **Fit Scores**, **Missing Documents**, and **Clickable Official Sources**.

### 2. Scam Shield (WhatsApp &amp; Link Verifier)
* Paste any suspicious WhatsApp/Facebook forward or scholarship link directly into **Scam Shield** (or test with the built-in EasyPaisa sample forward).
* `verifier_agent` inspects redirects, flags URL shorteners and free blog builders (`.blogspot.com`, `.wordpress.com`), scans for fee/CNIC/WhatsApp patterns, and surfaces official `.gov.pk` / `.edu.pk` alternatives.

### 3. Application Studio &amp; Approval-Gated Tracker
* Inspect the **Critic Agent Self-Correction Log** (`Draft v1 Excerpt` vs. `Critic Feedback` &amp; loop iterations).
* Edit the tailored **Statement of Purpose**, copy tailored **CV Bullet Improvements**, and refine the **Outreach Email**.
* Click **Review &amp; Approve Package** to confirm before generating `.ics` reminders (7-day &amp; 2-day `VALARM`), Google Calendar links, Gmail compose links, and saving to the **Firestore Application Tracker**.

---

## 🛡️ Security, Guardrails &amp; Reliability

* **SSRF Protection:** `inspect_url_and_domain` validates `http`/`https` schemes and resolves hostnames via `socket.getaddrinfo`, blocking private, loopback, link-local, and reserved IPs.
* **XSS &amp; URL Sanitization:** Frontend `app.js` escapes every model-generated field (`escapeHtml`) and restricts clickable links to `http:` / `https:` (`safeHref`).
* **Rate-Limit Resilience:** `invoke_adk_agent` implements exponential backoff (`2s / 5s / 10s`) on Vertex AI `429 RESOURCE_EXHAUSTED`, paired with bounded `asyncio.Semaphore(2)` verification concurrency.
* **Zero-OAuth Friction + Human Approval Gate:** Nothing is sent or booked automatically; `.ics`, Google Calendar deep links, and Gmail/`mailto:` links work cleanly for any judge or student without OAuth app-verification walls.

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Agent Framework** | Google Agent Development Kit (`google-adk==2.15.1`), `google-genai==2.34.0` |
| **AI Model &amp; Search** | Gemini `gemini-3-flash-preview` on Vertex AI (`global`) with Google Search Grounding |
| **Backend API** | Python 3.13, FastAPI (`0.165.0`), Uvicorn, Server-Sent Events (SSE), PyMuPDF (`pymupdf`) |
| **Database &amp; Auth** | Firebase Firestore (Native, `us-central1`), Firebase Auth (Google Sign-In + Guest mode) |
| **Frontend UI** | Vanilla HTML5, CSS3 (Glassmorphism + Ambient Aurora + Spotlight), ES Modules JS |
| **Hosting &amp; Compute** | Google Cloud Run (`300s` timeout, `1Gi` RAM) &amp; Firebase Hosting |

---

## 📁 Project Structure

```text
OpportunityOps/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── orchestrator.py     # Root LlmAgent + SSE discovery, scam &amp; draft pipelines
│   │   │   ├── scout.py            # Search-grounded opportunity discovery agent
│   │   │   ├── verifier.py         # Adversarial URL/domain &amp; scam auditor + official search AgentTool
│   │   │   ├── matcher.py          # CV-to-opportunity scoring agent
│   │   │   ├── drafter.py          # LoopAgent (sop_writer_agent + sop_critic_agent)
│   │   │   ├── planner.py          # Approval-gated calendar &amp; email prep agent
│   │   │   ├── runner_utils.py     # ADK Runner + InMemorySessionService + 429 retry backoff
│   │   │   └── tools.py            # SSRF-safe URL inspector, scam scanner, action package builder
│   │   ├── models/
│   │   │   └── schemas.py          # Shared Pydantic schemas
│   │   ├── services/
│   │   │   ├── action_links.py     # RFC-5545 .ics generator + Google Calendar/Gmail/mailto builders
│   │   │   ├── cv_parser.py        # PyMuPDF text extraction + Gemini CV parser + sample PK CV
│   │   │   ├── firestore_db.py     # Firestore CRUD for applications &amp; scam audit logs
│   │   │   └── json_utils.py       # Resilient JSON extractor for LLM outputs
│   │   ├── config.py               # Vertex AI &amp; runtime settings
│   │   └── main.py                 # FastAPI endpoints &amp; SSE streaming
│   ├── tests/
│   │   ├── test_agents.py          # Unit tests for ADK graph, scam rules, SSRF guard, .ics builder
│   │   └── test_api.py             # FastAPI TestClient endpoint &amp; tracker CRUD tests
│   ├── Dockerfile                  # Cloud Run Python 3.13 container
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── favicon.svg                 # Intertwined "oo" SVG brand mark &amp; site favicon
│   ├── index.html                  # SaaS Landing Homepage + 3-Tab Glassmorphic Workspace
│   ├── styles.css                  # Realistic glassmorphism, aurora orbs, spotlight &amp; responsive CSS
│   ├── app.js                      # Landing/App router, SSE reader, Scam Shield, Studio, Modal
│   └── firebase-config.js          # Firebase Auth (Google Sign-In + Guest fallback)
├── docs/
│   ├── ARCHITECTURE.md             # Detailed multi-agent &amp; module architecture
│   ├── API.md                      # REST &amp; SSE API contract
│   └── DEPLOYMENT.md               # Cloud Run, Firebase &amp; buildathon setup guide
├── firebase.json                   # Firebase Hosting + Firestore rules config
├── firestore.rules
└── .firebaserc
```

---

## 💻 Quick Start (Local Development)

<details>
<summary><strong>1. Prerequisites &amp; Environment Setup</strong></summary>

* Python `3.11+` (`3.13` recommended) and `uv` or `pip`
* Google Cloud CLI (`gcloud`) authenticated with Application Default Credentials (`gcloud auth application-default login`) or a Gemini API key

</details>

### Backend (FastAPI + Google ADK)

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate      # Windows (or: source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8080
```

### Frontend (Vanilla HTML/CSS/JS)

```bash
python -m http.server 5500 --directory frontend
```

Open **`http://localhost:5500`** in your browser (`app.js` automatically connects to `http://127.0.0.1:8080/api/...` in local dev).

---

## ☁️ Deployment (Cloud Run &amp; Firebase)

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full provisioning steps.

```bash
# 1. Deploy FastAPI + Google ADK backend to Cloud Run
gcloud run deploy opportunityops-api \
  --source backend \
  --project=opportunityops \
  --region=us-central1 \
  --allow-unauthenticated \
  --memory=1Gi \
  --timeout=300 \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=opportunityops,GOOGLE_CLOUD_LOCATION=global,GEMINI_MODEL=gemini-3-flash-preview"

# 2. Deploy frontend & Firestore rules to Firebase
firebase deploy --only hosting,firestore:rules --project=opportunityops
```

---

## ✅ Testing &amp; Verification

Run the automated backend unit &amp; API test suite:

```bash
backend/.venv/Scripts/python.exe -m pytest backend/tests -v
```

| Verification Layer | Result | Details |
| :--- | :--- | :--- |
| **Local Unit &amp; API Suite (`pytest`)** | **10 / 10 Passed** | Covers ADK sub-agent graph, EasyPaisa/WhatsApp scam detection, SSRF blocking, `.ics` generation, JSON parsing, and FastAPI endpoints (`test_agents.py`, `test_api.py`). |
| **Live Production E2E** | **Passed** | Verified `/api/health` (`firestore_active: True`), real PDF CV parsing, Scam Shield (`Flagged` &amp; `Verified`), SSE discovery stream, Drafter `LoopAgent`, and Firestore CRUD on Cloud Run + Firebase Hosting. |
| **Browser UAT (Desktop &amp; Mobile)** | **0 Console Errors** | Tested across `1280×800` and `390×844` on `https://opportunityops.web.app` covering Landing, 1-Click Sample CV, Discover &amp; Match, Scam Shield, Drafter Studio, and Tracker lifecycle. |

---

## 📚 Documentation

* [Architecture &amp; Agent Design](docs/ARCHITECTURE.md)
* [Backend API Reference](docs/API.md)
* [Setup &amp; Deployment Guide](docs/DEPLOYMENT.md)

---

<div align="center">

Made with ❤️ by <a href="https://abdulhayykhan.dev/"><strong>Abdul Hayy Khan</strong></a>

</div>
