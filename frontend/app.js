import { initAuth, loginWithGoogle, logoutUser } from "./firebase-config.js?v=4";

const API_BASE =
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
  window.location.port !== "8080"
    ? "http://127.0.0.1:8080"
    : window.location.hostname.endsWith(".web.app") || window.location.hostname.endsWith(".firebaseapp.com")
      ? "https://opportunityops-api-1092790693842.us-central1.run.app"
      : "";

const AGENT_INFO = {
  orchestrator: {
    badge: "ADK LlmAgent Coordinator",
    title: "Root Orchestrator (orchestrator_agent)",
    desc: "Plans and routes across full opportunity discovery, standalone Scam Shield checks, and SOP drafting—enforcing strict rules so flagged scams never reach Matcher and external packages never fire without student approval.",
    specs: ["Dynamic Intent Routing", "Shared ADK session.state", "Verification Gatekeeper", "Approval Enforcement"],
  },
  scout: {
    badge: "Google Search Grounding",
    title: "1. Scout Agent (scout_agent)",
    desc: "Queries live scholarships, fellowships, and internships via Vertex AI Google Search Grounding—extracting deadlines, funding, eligibility criteria, and real source URLs.",
    specs: ["google_search tool", "Live 2026/2027 Programs", "HEC • PEEF • Fulbright • DAAD", "Structured JSON Output"],
  },
  verifier: {
    badge: "Adversarial Scam Shield",
    title: "2. Verifier Agent (verifier_agent)",
    desc: "Independently audits Scout's links (and pasted WhatsApp/FB forwards) in bounded parallel calls—inspecting HTTP redirects, blocking SSRF/shorteners, detecting EasyPaisa/fee scams, and cross-checking official domains.",
    specs: ["inspect_url_and_domain", "analyze_scam_text", "Official Domain Cross-Check", "Trust Score 0–100"],
  },
  matcher: {
    badge: "Pakistani Grading Aware",
    title: "3. Matcher Agent (matcher_agent)",
    desc: "Evaluates verified opportunities against the student's uploaded PDF CV (PyMuPDF + Gemini)—converting CGPA/FSc percentages, highlighting match reasons, and flagging missing documents like IELTS or HEC attestation.",
    specs: ["PyMuPDF + Gemini Parser", "CGPA & % Scale Context", "Missing Document Gaps", "Strategic Angle"],
  },
  drafter: {
    badge: "ADK LoopAgent (Writer ↔ Critic)",
    title: "4. Drafter Agent (drafter_agent)",
    desc: "Runs an iterative Writer-Critic loop: Writer drafts a tailored SOP, 3 CV bullets, and an email; Critic audits every line against CV facts, blocks clichés/hallucinations, and triggers revision before approving.",
    specs: ["Writer → Critic Loop", "Zero Fabricated Claims", "Visible Revision Log", "3 Custom CV Bullets"],
  },
  planner: {
    badge: "Human-in-the-Loop",
    title: "5. Planner Agent (planner_agent)",
    desc: "Generates RFC-5545 .ics calendar reminders (7-day & 2-day alerts), Google Calendar deep links, and Gmail/mailto drafts—saving to Firestore Tracker only after explicit student approval.",
    specs: [".ics 7d/2d Reminders", "Zero-OAuth Calendar & Gmail", "Firestore Tracker", "Mandatory Approval Modal"],
  },
};

const state = {
  user: { uid: "demo-user", displayName: "Guest Student", isGuest: true },
  cvProfile: null,
  results: [],
  selectedItem: null,
  currentDraft: null,
  approvedPlan: null,
};

const $ = (id) => document.getElementById(id);

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeHref(url) {
  try {
    const parsed = new URL(String(url));
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return parsed.href;
    }
  } catch {
    // ignore invalid URLs
  }
  return "#";
}

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 3200);
}

/* ==================== VIEW NAVIGATION (LANDING <-> WORKSPACE) ==================== */
function showView(viewName, targetTab = null) {
  const isApp = viewName === "app";
  $("landing-view").classList.toggle("hidden", isApp);
  $("app-view").classList.toggle("hidden", !isApp);
  $("landing-nav").classList.toggle("hidden", isApp);
  $("landing-actions").classList.toggle("hidden", isApp);
  $("app-actions").classList.toggle("hidden", !isApp);

  if (isApp) {
    if (targetTab) switchTab(targetTab);
    if (window.location.hash !== "#app") {
      history.replaceState(null, "", "#app");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  } else {
    if (window.location.hash === "#app") {
      history.replaceState(null, "", "#home");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabName}`);
  });
}

/* ==================== INTERACTIVE LANDING EFFECTS ==================== */
function initSpotlightAndReveal() {
  document.querySelectorAll("[data-spotlight]").forEach((el) => {
    el.addEventListener("mousemove", (e) => {
      const rect = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${e.clientX - rect.left}px`);
      el.style.setProperty("--my", `${e.clientY - rect.top}px`);
    });
  });

  const revealEls = document.querySelectorAll("[data-reveal]");
  if (!("IntersectionObserver" in window)) {
    revealEls.forEach((el) => el.classList.add("revealed"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("revealed");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12 }
  );
  revealEls.forEach((el) => observer.observe(el));
}

function renderAgentDetail(key) {
  const info = AGENT_INFO[key];
  if (!info) return;
  document.querySelectorAll(".agent-pill").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.agentInfo === key);
  });
  $("agent-detail-badge").textContent = info.badge;
  $("agent-detail-title").textContent = info.title;
  $("agent-detail-desc").textContent = info.desc;
  $("agent-detail-specs").innerHTML = info.specs
    .map((s) => `<span class="spec-chip">${escapeHtml(s)}</span>`)
    .join("");
}

async function checkFooterHealth() {
  const pill = $("live-status-pill");
  if (!pill) return;
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (!res.ok) throw new Error();
    const data = await res.json();
    pill.innerHTML = `<span class="pulse-dot"></span><span>API Live • ${escapeHtml(data.model)} • Firestore ${data.firestore_active ? "Connected" : "Ready"}</span>`;
  } catch {
    pill.innerHTML = `<span class="pulse-dot"></span><span>Cloud Run API Ready</span>`;
  }
}

/* ==================== WORKSPACE LOGIC ==================== */
function resetStepper() {
  document.querySelectorAll(".step-node").forEach((el) => {
    el.classList.remove("running", "done");
  });
}

function updateStepper(agent, status, message) {
  if (message) {
    $("pipeline-status-text").textContent = message;
  }
  const node = document.querySelector(`.step-node[data-agent="${agent}"]`);
  if (!node) return;
  node.classList.remove("running", "done");
  if (status === "running" || status === "done") {
    node.classList.add(status);
  }
}

function renderCVPreview(profile) {
  state.cvProfile = profile;
  $("cv-preview").classList.remove("hidden");
  $("cv-name").textContent = profile.name || "Student Profile";
  $("cv-edu").textContent = [profile.degree, profile.university].filter(Boolean).join(" • ");
  $("cv-gpa").textContent = profile.gpa_or_percentage || "Profile Loaded";

  const skillsEl = $("cv-skills");
  skillsEl.innerHTML = (profile.skills || [])
    .slice(0, 10)
    .map((s) => `<span class="chip">${escapeHtml(s)}</span>`)
    .join("");
}

function trustBadgeClass(status) {
  if (status === "Verified") return "pill-emerald";
  if (status === "Flagged") return "pill-red";
  return "pill-amber";
}

function renderOpportunities(items) {
  state.results = items;
  const listEl = $("opportunities-list");
  const emptyEl = $("opportunities-empty");

  if (!items.length) {
    listEl.innerHTML = "";
    emptyEl.classList.remove("hidden");
    emptyEl.innerHTML = "<h3>No opportunities returned</h3><p>Try broadening your search keywords or region.</p>";
    return;
  }

  emptyEl.classList.add("hidden");
  listEl.innerHTML = items
    .map((entry, idx) => {
      const opp = entry.opportunity;
      const ver = entry.verification;
      const match = entry.match;
      const isFlagged = ver.trust_status === "Flagged";
      const safeUrl = safeHref(ver.final_url || opp.source_url);

      return `
        <article class="opp-card ${isFlagged ? "flagged" : ""}">
          <div class="opp-top">
            <div>
              <h3 class="opp-title">${escapeHtml(opp.title)}</h3>
              <div class="small muted">${escapeHtml(opp.organization)} • ${escapeHtml(opp.category)}</div>
            </div>
            <div class="opp-badges">
              <span class="pill ${trustBadgeClass(ver.trust_status)}">
                ${escapeHtml(ver.trust_status)} (${Number(ver.trust_score)}/100)
              </span>
              ${
                match
                  ? `<span class="pill pill-blue">${Number(match.fit_score)}% Fit</span>`
                  : ""
              }
            </div>
          </div>

          <div class="opp-meta">
            <span><strong>Deadline:</strong> ${escapeHtml(opp.deadline)}</span>
            <span><strong>Funding:</strong> ${escapeHtml(opp.funding || "See official page")}</span>
            <span><strong>Location:</strong> ${escapeHtml(opp.location || "Check details")}</span>
          </div>

          <p class="small">${escapeHtml(opp.summary)}</p>

          ${
            match
              ? `<div class="opp-columns">
                  <div class="mini-box">
                    <strong>Why You Match</strong>
                    <ul>${(match.match_reasons || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>
                  </div>
                  <div class="mini-box">
                    <strong>Missing / Watch Items</strong>
                    <ul>${(match.missing_requirements || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>
                  </div>
                </div>`
              : ""
          }

          <div class="mini-box small">
            <strong>Verifier Note:</strong> ${escapeHtml(ver.verdict_summary)}
            ${
              ver.red_flags && ver.red_flags.length
                ? `<div class="muted" style="margin-top:4px;">Red flags: ${escapeHtml(ver.red_flags.join(" | "))}</div>`
                : ""
            }
          </div>

          <div class="opp-footer">
            <a class="link-inline" href="${safeUrl}" target="_blank" rel="noopener">
              Open Official Source (${escapeHtml(ver.domain || "link")}) ↗
            </a>
            ${
              isFlagged
                ? `<span class="small" style="color:#f87171;">Blocked from drafting due to scam risk</span>`
                : `<button class="btn btn-primary btn-sm draft-trigger-btn" data-index="${idx}" type="button">
                    Draft Tailored Application →
                  </button>`
            }
          </div>
        </article>
      `;
    })
    .join("");

  document.querySelectorAll(".draft-trigger-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.index);
      openDraftStudio(state.results[idx]);
    });
  });
}

async function handleSampleCV() {
  const res = await fetch(`${API_BASE}/api/cv/sample`);
  if (!res.ok) throw new Error("Failed to load sample CV");
  const profile = await res.json();
  renderCVPreview(profile);
  $("cv-file-label").textContent = "Loaded: Sample Pakistani CS Student CV";
  showToast("Loaded Ayesha Siddiqui's sample Pakistani CS CV");
}

async function handleCVUpload(file) {
  if (!file) return;
  $("cv-file-label").textContent = `Parsing ${file.name}...`;
  const form = new FormData();
  form.append("file", file);

  const res = await fetch(`${API_BASE}/api/cv/parse`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "CV upload failed" }));
    $("cv-file-label").textContent = "Click to select a PDF (max 5 MB)";
    throw new Error(err.detail || "Could not parse PDF");
  }
  const profile = await res.json();
  renderCVPreview(profile);
  $("cv-file-label").textContent = `Parsed: ${file.name}`;
  showToast("CV parsed successfully!");
}

async function runDiscoveryStream(e) {
  e.preventDefault();
  if (!state.cvProfile) {
    await handleSampleCV();
  }

  const btn = $("discover-btn");
  btn.disabled = true;
  btn.textContent = "Agents Running...";
  resetStepper();
  $("opportunities-list").innerHTML = "";
  $("opportunities-empty").classList.add("hidden");

  try {
    const response = await fetch(`${API_BASE}/api/discover/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cv_profile: state.cvProfile,
        query: $("query-input").value.trim(),
        category: $("category-select").value,
        target_region: $("region-select").value,
        max_results: 4,
      }),
    });

    if (!response.ok || !response.body) {
      throw new Error(`Server error (${response.status})`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const chunks = buffer.split("\n\n");
      buffer = chunks.pop() || "";

      for (const chunk of chunks) {
        const lines = chunk.split("\n");
        let eventName = "message";
        let dataLine = "";
        for (const line of lines) {
          if (line.startsWith("event:")) eventName = line.slice(6).trim();
          if (line.startsWith("data:")) dataLine += line.slice(5).trim();
        }
        if (!dataLine) continue;
        const payload = JSON.parse(dataLine);

        if (eventName === "step") {
          updateStepper(payload.agent, payload.status, payload.message);
        } else if (eventName === "complete") {
          updateStepper("orchestrator", "done");
          updateStepper("matcher", "done", `Done — ${payload.items.length} opportunities audited & ranked.`);
          renderOpportunities(payload.items || []);
        } else if (eventName === "error") {
          throw new Error(payload.message || "Pipeline error");
        }
      }
    }
  } catch (err) {
    showToast(err.message);
    $("pipeline-status-text").textContent = `Error: ${err.message}`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Run Multi-Agent Search & Verify";
  }
}

async function runScamShield(e) {
  e.preventDefault();
  const input = $("scam-input").value.trim();
  if (!input) return;

  const btn = $("scam-btn");
  btn.disabled = true;
  btn.textContent = "Auditing with Verifier...";
  const box = $("scam-result");
  box.classList.add("hidden");

  try {
    const res = await fetch(
      `${API_BASE}/api/scam-check?user_id=${encodeURIComponent(state.user.uid)}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text_or_url: input }),
      }
    );
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: `Verification failed (${res.status})` }));
      throw new Error(err.detail || "Verification failed");
    }
    const v = await res.json();

    box.classList.remove("hidden");
    box.innerHTML = `
      <div class="opp-top">
        <div>
          <span class="pill ${trustBadgeClass(v.trust_status)}">
            ${escapeHtml(v.trust_status)} — Trust Score ${Number(v.trust_score)}/100
          </span>
          <h3 style="margin:10px 0 4px;">${escapeHtml(v.title || v.domain || "Scam Audit Verdict")}</h3>
        </div>
      </div>
      <p>${escapeHtml(v.verdict_summary)}</p>
      <div class="opp-columns">
        <div class="mini-box">
          <strong>Red Flags</strong>
          <ul>${
            (v.red_flags || []).length
              ? v.red_flags.map((f) => `<li>${escapeHtml(f)}</li>`).join("")
              : "<li>No major red flags detected</li>"
          }</ul>
        </div>
        <div class="mini-box">
          <strong>Positive Signals &amp; Evidence</strong>
          <ul>
            ${(v.positive_signals || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("")}
            ${(v.evidence_urls || [])
              .map(
                (u) =>
                  `<li><a class="link-inline" href="${safeHref(u)}" target="_blank" rel="noopener">${escapeHtml(u)}</a></li>`
              )
              .join("")}
          </ul>
        </div>
      </div>
      ${
        v.official_alternative_url
          ? `<div class="small">Official Link: <a class="link-inline" href="${safeHref(v.official_alternative_url)}" target="_blank" rel="noopener">${escapeHtml(v.official_alternative_url)}</a></div>`
          : ""
      }
    `;
  } catch (err) {
    box.classList.remove("hidden");
    box.innerHTML = `<div class="pill pill-red">Error</div><p style="margin-top:8px;">${escapeHtml(err.message)}</p>`;
    showToast(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Audit with Verifier Agent";
  }
}

async function openDraftStudio(entry) {
  state.selectedItem = entry;
  switchTab("studio");
  $("studio-opp-title").textContent = `${entry.opportunity.title} — ${entry.opportunity.organization}`;
  $("redraft-btn").disabled = false;
  await generateDraft();
}

async function generateDraft() {
  if (!state.selectedItem || !state.cvProfile) return;
  $("studio-loading").classList.remove("hidden");
  $("critic-box").classList.add("hidden");
  $("draft-workspace").classList.add("hidden");
  $("redraft-btn").disabled = true;

  try {
    const res = await fetch(`${API_BASE}/api/draft`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cv_profile: state.cvProfile,
        opportunity: state.selectedItem.opportunity,
        match: state.selectedItem.match,
        tone: $("tone-select").value,
      }),
    });
    if (!res.ok) throw new Error("Could not generate draft");
    const draft = await res.json();
    state.currentDraft = draft;

    $("critic-box").classList.remove("hidden");
    $("critic-iterations").textContent = `${draft.iterations_used} Loop Pass(es)`;
    $("critic-feedback").textContent = draft.critic_feedback;
    $("draft-v1-excerpt").textContent = draft.draft_v1_excerpt || "Initial draft validated on first pass.";

    $("draft-workspace").classList.remove("hidden");
    $("sop-textarea").value = draft.sop_text;
    $("cv-bullets-list").innerHTML = (draft.cv_bullet_suggestions || [])
      .map((b) => `<li>${escapeHtml(b)}</li>`)
      .join("");
    $("email-to-input").value = state.selectedItem.opportunity.contact_email || "";
    $("email-subject-input").value = draft.email_subject;
    $("email-body-textarea").value = draft.email_body;
  } catch (err) {
    showToast(err.message);
  } finally {
    $("studio-loading").classList.add("hidden");
    $("redraft-btn").disabled = false;
  }
}

function openApprovalModal() {
  if (!state.selectedItem) return;
  $("modal-opp-title").textContent = state.selectedItem.opportunity.title;
  $("modal-deadline").textContent = state.selectedItem.opportunity.deadline;
  $("modal-subject").textContent = $("email-subject-input").value;
  $("modal-actions-before").classList.remove("hidden");
  $("modal-actions-after").classList.add("hidden");
  $("approval-modal").classList.remove("hidden");
}

function closeApprovalModal() {
  $("approval-modal").classList.add("hidden");
}

async function confirmAndApprovePlan() {
  const btn = $("confirm-approve-btn");
  btn.disabled = true;
  btn.textContent = "Saving...";

  try {
    const res = await fetch(`${API_BASE}/api/plan/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: state.user.uid,
        opportunity: state.selectedItem.opportunity,
        recipient_email: $("email-to-input").value.trim(),
        email_subject: $("email-subject-input").value.trim(),
        email_body: $("email-body-textarea").value.trim(),
        deadline: state.selectedItem.opportunity.deadline,
        sop_text: $("sop-textarea").value,
      }),
    });
    if (!res.ok) throw new Error("Failed to approve plan");
    const plan = await res.json();
    state.approvedPlan = plan;

    $("gcal-link").href = safeHref(plan.google_calendar_url);
    $("gmail-link").href = safeHref(plan.gmail_compose_url);
    $("mailto-link").href = plan.mailto_url;

    $("modal-actions-before").classList.add("hidden");
    $("modal-actions-after").classList.remove("hidden");
    await loadTracker();
    showToast("Package approved and saved to tracker!");
  } catch (err) {
    showToast(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Approve & Save Package";
  }
}

function downloadICS(icsText, filename = "opportunityops-deadline.ics") {
  const blob = new Blob([icsText], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

async function loadTracker() {
  try {
    const res = await fetch(
      `${API_BASE}/api/applications?user_id=${encodeURIComponent(state.user.uid)}`
    );
    if (!res.ok) return;
    const apps = await res.json();
    $("tracker-badge").textContent = apps.length;

    const container = $("tracker-list");
    if (!apps.length) {
      container.innerHTML =
        '<p class="muted small">No saved applications yet. Approve a draft package to add deadlines &amp; drafts.</p>';
      return;
    }

    container.innerHTML = apps
      .map(
        (app) => `
        <div class="tracker-item">
          <div class="tracker-top">
            <div>
              <strong>${escapeHtml(app.opportunity_title)}</strong>
              <div class="small muted">${escapeHtml(app.organization)} • Due: ${escapeHtml(app.deadline)}</div>
            </div>
            <span class="pill ${app.status === "Submitted" ? "pill-emerald" : "pill-blue"}">
              ${escapeHtml(app.status)}
            </span>
          </div>
          <div class="tracker-actions">
            <a class="btn btn-outline btn-xs" href="${safeHref(app.google_calendar_url)}" target="_blank" rel="noopener">Calendar ↗</a>
            <a class="btn btn-outline btn-xs" href="${safeHref(app.gmail_compose_url)}" target="_blank" rel="noopener">Gmail Draft ↗</a>
            ${
              app.status !== "Submitted"
                ? `<button class="btn btn-ghost btn-xs mark-submitted-btn" data-id="${escapeHtml(app.id)}" type="button">Mark Submitted</button>`
                : ""
            }
            <button class="btn btn-ghost btn-xs delete-app-btn" data-id="${escapeHtml(app.id)}" type="button">Delete</button>
          </div>
        </div>
      `
      )
      .join("");

    document.querySelectorAll(".mark-submitted-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await fetch(`${API_BASE}/api/applications/${encodeURIComponent(btn.dataset.id)}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ user_id: state.user.uid, status: "Submitted" }),
        });
        await loadTracker();
      });
    });

    document.querySelectorAll(".delete-app-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await fetch(
          `${API_BASE}/api/applications/${encodeURIComponent(btn.dataset.id)}?user_id=${encodeURIComponent(state.user.uid)}`,
          { method: "DELETE" }
        );
        await loadTracker();
      });
    });
  } catch {
    // non-fatal
  }
}

/* ==================== WIRE ALL EVENTS ==================== */
// Landing <-> App routing
$("brand-home-btn").addEventListener("click", (e) => {
  e.preventDefault();
  showView("landing");
});
$("back-home-btn").addEventListener("click", () => showView("landing"));
$("enter-app-btn").addEventListener("click", () => showView("app", "discover"));
$("bottom-launch-btn").addEventListener("click", () => showView("app", "discover"));
$("agent-try-btn").addEventListener("click", () => showView("app", "discover"));
$("nav-scam-btn").addEventListener("click", () => showView("app", "scam"));
$("hero-scam-btn").addEventListener("click", () => showView("app", "scam"));
$("hero-launch-btn").addEventListener("click", async () => {
  showView("app", "discover");
  if (!state.cvProfile) {
    try {
      await handleSampleCV();
    } catch (err) {
      showToast(err.message);
    }
  }
});

// Interactive Agent Showcase on Landing
document.querySelectorAll(".agent-pill").forEach((btn) => {
  btn.addEventListener("click", () => renderAgentDetail(btn.dataset.agentInfo));
});
renderAgentDetail("orchestrator");

// Workspace Tabs
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

$("sample-cv-btn").addEventListener("click", () => {
  handleSampleCV().catch((err) => showToast(err.message));
});

$("cv-file-input").addEventListener("change", (e) => {
  const file = e.target.files?.[0];
  if (file) {
    handleCVUpload(file).catch((err) => showToast(err.message));
  }
});

$("discover-form").addEventListener("submit", runDiscoveryStream);

$("sample-scam-btn").addEventListener("click", () => {
  $("scam-input").value =
    "URGENT! HEC Prime Minister Laptop & Scholarship Scheme 2026! Guaranteed selection for BS/MS students. " +
    "Pay Rs. 1,800 processing fee via EasyPaisa/JazzCash and send CNIC on WhatsApp +923001234567. " +
    "Apply now: http://hec-pm-scholarship-pk.blogspot.com/apply";
});

$("scam-form").addEventListener("submit", runScamShield);
$("redraft-btn").addEventListener("click", generateDraft);
$("copy-sop-btn").addEventListener("click", async () => {
  await navigator.clipboard.writeText($("sop-textarea").value);
  showToast("SOP copied to clipboard!");
});

$("open-approval-btn").addEventListener("click", openApprovalModal);
$("close-modal-btn").addEventListener("click", closeApprovalModal);
$("cancel-approve-btn").addEventListener("click", closeApprovalModal);
$("confirm-approve-btn").addEventListener("click", confirmAndApprovePlan);
$("download-ics-btn").addEventListener("click", () => {
  if (state.approvedPlan?.ics_content) {
    downloadICS(state.approvedPlan.ics_content);
  }
});
$("refresh-tracker-btn").addEventListener("click", loadTracker);

initAuth((user) => {
  state.user = user;
  $("user-pill").textContent = user.displayName;
  $("auth-btn").textContent = user.isGuest ? "Sign in with Google" : "Sign out";
  loadTracker();
});

$("auth-btn").addEventListener("click", async () => {
  try {
    if (state.user.isGuest) {
      await loginWithGoogle();
    } else {
      await logoutUser();
    }
  } catch {
    showToast("Google Sign-In unavailable until enabled in Firebase Auth; Guest mode works fully!");
  }
});

initSpotlightAndReveal();
checkFooterHealth();

if (window.location.hash === "#app") {
  showView("app", "discover");
}
