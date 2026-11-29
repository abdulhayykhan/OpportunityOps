# OpportunityOps Backend API Documentation

Base URL (Local): `http://localhost:8080`  
Base URL (Deployed): Cloud Run service URL (or Firebase Hosting `/api/**` rewrite)

---

## Endpoints

### `GET /api/health`
Returns service health, active GCP project, Gemini model, Firestore connectivity status, and registered ADK agents.

### `GET /api/cv/sample`
Returns a pre-parsed sample Pakistani BS Computer Science CV (`CVProfile`) for instant 1-click testing.

### `POST /api/cv/parse`
* **Input:** `multipart/form-data` with `file` (`.pdf`, max 5 MB)
* **Behavior:** Extracts PDF text via PyMuPDF and parses structured student profile via Gemini.
* **Output:** `CVProfile` JSON

### `POST /api/discover/stream`
* **Input:** `DiscoveryRequest` (`cv_profile`, `query`, `category`, `target_region`, `max_results`)
* **Behavior:** Streams Server-Sent Events (`text/event-stream`) across `Orchestrator` → `Scout` → parallel `Verifier` → `Matcher`.
* **Events:**
  * `event: step` — `{"agent": "scout|verifier|matcher|orchestrator", "status": "running|done", "message": "..."}`
  * `event: complete` — `{"items": [OpportunityWithMatch...], "flagged_count": int}`
  * `event: error` — `{"message": "..."}`

### `POST /api/scam-check?user_id=<id>`
* **Input:** `{"text_or_url": "..."}`
* **Behavior:** Runs `verifier_agent` directly (URL/domain audit + scam-phrase scanner + Google Search official-source cross-check) and logs to Firestore `scam_logs`.
* **Output:** `VerificationResult` (`Verified` | `Caution` | `Flagged`, trust score, red flags, evidence URLs).

### `POST /api/draft`
* **Input:** `DraftRequest` (`cv_profile`, `opportunity`, `match`, `tone`)
* **Behavior:** Runs `drafter_agent` (`LoopAgent` with `sop_writer_agent` + `sop_critic_agent`) to produce a fact-checked SOP, 3 CV bullet suggestions, and an email draft along with critic audit notes.
* **Output:** `DraftPackage`

### `POST /api/plan/approve`
* **Input:** `ApprovePlanRequest`
* **Behavior:** Executed **only after student approval**; generates RFC-5545 `.ics` file content, Google Calendar deep link, Gmail compose URL, `mailto:` URL, and persists the `ActionPlan` in Firestore `applications`.

### `GET /api/applications?user_id=<id>`
Lists saved applications for `user_id` sorted newest first.

### `PATCH /api/applications/{app_id}`
Updates tracker status (`Pending Approval` | `Approved` | `Submitted`).

### `DELETE /api/applications/{app_id}?user_id=<id>`
Deletes an application record owned by `user_id`.
