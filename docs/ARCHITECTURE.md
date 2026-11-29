# OpportunityOps Architecture & Agent Design

## 1. System Overview
OpportunityOps is built on **Google Agent Development Kit (`google-adk`)** backed by **Gemini on Vertex AI** (`opportunityops`, `us-central1`), **Cloud Run** (FastAPI + SSE), **Firebase Firestore** (Native), and a **Vanilla HTML/CSS/JS** frontend hosted on **Firebase Hosting**.

---

## 2. Multi-Agent Architecture

| Agent | ADK Type | Tools / Capabilities | Primary Responsibility |
| :--- | :--- | :--- | :--- |
| `orchestrator_agent` | `LlmAgent` | Sub-agent delegation (`Scout`, `Verifier`, `Matcher`, `Drafter`, `Planner`) | Routes discovery, standalone Scam Shield, and drafting flows; enforces verification & human-approval guardrails. |
| `scout_agent` | `LlmAgent` | `google_search` grounding | Discovers live scholarships & internships and extracts structured deadlines, eligibility, funding, and URLs. |
| `verifier_agent` | `LlmAgent` | `inspect_url_and_domain`, `google_search` | Cross-checks official domains (`.edu.pk`, `.gov.pk`, official portals), detects registration-fee scams/shortlinks/expired dates, and powers standalone **Scam Shield**. |
| `matcher_agent` | `LlmAgent` | `parse_cv_pdf` (PyMuPDF + Gemini) | Evaluates student CV against verified opportunities, converts Pakistani grading context, and outputs ranked fit scores, reasons, and missing document gaps. |
| `drafter_agent` | `LoopAgent` | `sop_writer` + `sop_critic` | Generates tailored SOP, CV bullet suggestions, and inquiry email; `sop_critic` audits against CV facts and clichés before final approval. |
| `planner_agent` | `LlmAgent` | `build_calendar_package`, `build_email_package` | Prepares `.ics` files, Google Calendar links, and editable email drafts gated behind explicit student approval. |

---

## 3. Cloud & Database Provisioning (Phase 1)
* **GCP Project:** `opportunityops` (`1092790693842`)
* **Enabled APIs:** `aiplatform.googleapis.com`, `run.googleapis.com`, `cloudbuild.googleapis.com`, `artifactregistry.googleapis.com`, `firestore.googleapis.com`, `firebase.googleapis.com`, `identitytoolkit.googleapis.com`
* **Firestore:** Native mode in `us-central1`
* **Local Environment:** Python 3.13 virtual environment (`backend/.venv`) with `google-adk==2.15.1`, `google-genai==2.34.0`, `fastapi==0.165.0`, `firebase-admin==7.8.0`.
