# OpportunityOps Architecture & Agent Design

## 1. System Overview
OpportunityOps is built on **Google Agent Development Kit (`google-adk==2.15.1`)** backed by **Gemini on Vertex AI** (`opportunityops`, `us-central1`), **Cloud Run** (FastAPI + SSE), **Firebase Firestore** (Native), and a **Vanilla HTML/CSS/JS** frontend hosted on **Firebase Hosting**.

---

## 2. Multi-Agent Architecture

| Agent | ADK Type | Tools / Capabilities | Primary Responsibility |
| :--- | :--- | :--- | :--- |
| `orchestrator_agent` | `LlmAgent` | Sub-agent delegation (`Scout`, `Verifier`, `Matcher`, `Drafter`, `Planner`) | Routes discovery, standalone Scam Shield, and drafting flows; enforces verification & human-approval guardrails. |
| `scout_agent` | `LlmAgent` | `google_search` grounding | Discovers live scholarships & internships and extracts structured deadlines, eligibility, funding, and URLs. |
| `verifier_agent` | `LlmAgent` | `inspect_url_and_domain`, `analyze_scam_text`, `AgentTool(official_search_agent)` | Cross-checks official domains (`.edu.pk`, `.gov.pk`, official portals), detects registration-fee/EasyPaisa/JazzCash/WhatsApp scams, blocks SSRF targets, and powers standalone **Scam Shield**. |
| `matcher_agent` | `LlmAgent` | Structured CV profile input | Evaluates student CV against verified opportunities, converts Pakistani grading context (CGPA/percentage), and outputs ranked fit scores, reasons, and missing document gaps. |
| `drafter_agent` | `LoopAgent` | `sop_writer_agent` + `sop_critic_agent` (`save_critic_review` + `exit_loop`) | Generates tailored SOP, 3 CV bullet suggestions, and inquiry email; `sop_critic_agent` audits against CV facts and clichés before exiting loop (`max_iterations=2`). |
| `planner_agent` | `LlmAgent` | `build_action_package` | Prepares `.ics` files (7-day & 2-day `VALARM`), Google Calendar deep links, and editable Gmail/`mailto:` drafts gated behind explicit student approval. |

---

## 3. Implemented Modules (Phase 2)
* `backend/app/config.py`: Pydantic `Settings` configuring Vertex AI (`GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `opportunityops`, `us-central1`).
* `backend/app/models/schemas.py`: Shared Pydantic models (`CVProfile`, `Opportunity`, `VerificationResult`, `MatchResult`, `DraftPackage`, `ActionPlan`).
* `backend/app/services/cv_parser.py`: PyMuPDF (`pymupdf`) PDF extraction + Gemini structured CV parsing + Pakistani CS student sample CV (`get_sample_cv()`).
* `backend/app/services/action_links.py`: RFC-5545 `.ics` builder and zero-OAuth Google Calendar / Gmail / `mailto:` link builders.
* `backend/app/agents/tools.py`: SSRF-guarded URL/domain inspector (`httpx` + `BeautifulSoup`) and Pakistani scholarship scam-phrase analyzer.
* `backend/tests/test_agents.py`: Verified unit tests (`6 passed`).

---

## 4. Cloud & Database Provisioning (Phase 1)
* **GCP Project:** `opportunityops` (`1092790693842`)
* **Enabled APIs:** `aiplatform.googleapis.com`, `run.googleapis.com`, `cloudbuild.googleapis.com`, `artifactregistry.googleapis.com`, `firestore.googleapis.com`, `firebase.googleapis.com`, `identitytoolkit.googleapis.com`
* **Firestore:** Native mode in `us-central1`
