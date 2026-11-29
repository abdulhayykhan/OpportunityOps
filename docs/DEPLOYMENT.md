# OpportunityOps Setup & Deployment Guide

## Live Production URLs
* **Web App (Firebase Hosting):** https://opportunityops.web.app
* **Backend API (Cloud Run):** https://opportunityops-api-1092790693842.us-central1.run.app
* **GCP Project:** `opportunityops` (`1092790693842`)
* **Billing Account:** `GDP Event Credit: Devfest buildathon` (`018E66-435DF7-9A63B8`)

---

## 1. Enabled Google Cloud APIs
```bash
gcloud config set project opportunityops
gcloud services enable \
  aiplatform.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  firestore.googleapis.com \
  firebase.googleapis.com \
  identitytoolkit.googleapis.com
```

---

## 2. Model & Region Configuration
* **Vertex AI Location:** `global`
* **Gemini Model:** `gemini-3-flash-preview` (supports Google Search grounding + ADK multi-agent orchestration)
* **Cloud Run Region:** `us-central1`
* **Firestore Location:** `us-central1` (Native mode)

---

## 3. Deploy Backend (Cloud Run)
```bash
gcloud run deploy opportunityops-api \
  --source backend \
  --project=opportunityops \
  --region=us-central1 \
  --allow-unauthenticated \
  --memory=1Gi \
  --timeout=300 \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=opportunityops,GOOGLE_CLOUD_LOCATION=global,GEMINI_MODEL=gemini-3-flash-preview"
```

---

## 4. Deploy Frontend & Firestore Rules (Firebase)
`firebase.json` rewrites `/api/**` directly to the `opportunityops-api` Cloud Run service in `us-central1`:
```bash
firebase deploy --only hosting,firestore:rules --project=opportunityops
```

---

## 5. Buildathon Submission Checklist (DevFest Pakistan 2026)
- [x] GitHub Repository: https://github.com/abdulhayykhan/OpportunityOps
- [x] Deployed Public Web App: https://opportunityops.web.app
- [x] Google Cloud Credits Redeemed & Linked to `opportunityops` (Vertex AI, Cloud Run, Artifact Registry, Cloud Build, Firestore, Firebase Hosting)
- [ ] Register team by **Tuesday, 1 Dec 2026**
- [ ] Record short Demo Video showing: CV Upload/Sample → Live Multi-Agent Discovery & Verification → Scam Shield → Drafter Critic Loop → Planner Approval & Tracker
- [ ] Submit form before **Friday, 4 Dec 2026, 11:59 PM PKT** with credit redemption + billing screenshots
