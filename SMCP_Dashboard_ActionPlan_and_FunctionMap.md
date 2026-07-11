# SMCP Compliance Dashboard — Function Map & Prioritized Action Plan

**Prepared for:** Franklin Nyairo
**Target scope:** Full thesis build — 36 variables (risk aspects) across 7 themes, per the canonical WP4.4 Maritime Communication Risk Matrix (`WP4.4 Activity guidelines FINAL.docx.md`, Annex 7.1), rules + SentenceTransformers, IALA V-103 risk stratification, expert (SUS) validation
**Input model:** Raw audio (chatter.ai ASR) **and** typed/spoken direct entry
**Hosting direction:** Self-managed VPS (EU), with existing cPanel shared hosting used only as domain/front-door or for the static Learning Module
**Date:** July 2026

---

## 0. Where the build stands vs. where the thesis says it should be

The live app is a single Streamlit file (`dashboard/app.py`, ~2,370 lines) on Streamlit Community Cloud. It looks like the thesis vision, but under the hood:

- **Detection is 11 rule-based regex checks**, not 36 variables and not the rules-plus-semantic hybrid the proposal promises. This is the central gap.
- **Most pages render mock/sample data** (`data/sample_session.py`) with a fallback pattern; real uploads populate only part of it.
- **No ASR, no SentenceTransformers, no LLM.** The audio upload is a placeholder that says "chatter.ai integration is configured" but is not wired to anything.
- **Login and GDPR are disabled** (`authenticated=True`, `gdpr_accepted=True` hardcoded).
- **All data is ephemeral** — SQLite `visitors.db` and session JSON are wiped on every redeploy.

None of this is a criticism of the work — it is a convincing, well-themed prototype shell. The job now is to make the engine real, make the data persist, and put it somewhere you control.

---

## PART A — FUNCTION MAP (≈40 planned functions → build status)

Status key: **✅ Done** (works on real data) · **🟡 Partial** (UI exists but runs on mock data, or only partially wired) · **⛔ Missing** (not built).

### Ingestion (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 1 | Audio File Upload & API Ingestion | 🟡 | Upload widget exists; routes to a chatter.ai placeholder — not connected. Mic recorder library already in `requirements.txt` but unused. |
| 2 | Enhanced Transcript Import (CSV/Excel/Word) | ✅ | Works — `test_transcript.csv` and the sample Excel files are analysed on upload. |
| 3 | Session Metadata Tagging | ✅ | Operator ID, date, scenario captured via the upload form. |
| 4 | Data Quality Validation | 🟡 | Minimal; no schema/quality checks on incoming transcripts. |
| 5 | GDPR Anonymisation Layer | ⛔ | Disabled. No PII redaction or anonymisation on ingest. |

### Detection (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 6 | 36-Variable SMCP Compliance Detection | 🟡 | **Only 11 rules implemented, covering 18 of the 36 WP4.4 risk aspects** (several only partially/weakly, see `Variable_Coverage_Tracker.md`) in `smcp_checker.py`. Core gap. |
| 7 | 7-Theme Classification | 🟡 | Themes exist as labels; not all 7 have real detectors. |
| 8 | Per-Utterance Confidence Scoring | 🟡 | Present in sample data; not produced by a real model. |
| 9 | Human Annotation Comparison | ⛔ | No annotation ingest or comparison. Required for Article I (precision/recall). |
| 10 | False Positive / Negative Flagging | ⛔ | No review/flagging workflow. |

### Risk (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 11 | Risk Tier Assignment (Critical/High/Advisory) | 🟡 | Rules carry tiers, but only for the 11 implemented checks. |
| 12 | IALA V-103 Domain Mapping | 🟡 | Present in sample data; no real mapping table driving it. |
| 13 | Session Risk Score Aggregation | 🟡 | Aggregates on sample/loaded data. |
| 14 | Risk Heatmap (Variable × Domain) | 🟡 | Renders on mock data. |
| 15 | Critical Violation Alert System | 🟡 | Visual only; no alerting logic. |

### Visualisation (8)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 16 | Session Compliance Summary Dashboard | ✅ | Renders (real when a session is loaded). |
| 17 | Variable-Level Compliance Bar Chart | ✅ | Plotly; works on loaded/sample data. |
| 18 | 7-Theme Radar Chart | ✅ | Works. |
| 19 | IALA V-103 Domain Performance Overview | 🟡 | Works but on mock domain mapping. |
| 20 | Annotated Transcript Viewer | ✅ | Colour-coded utterance view. |
| 21 | Operator Compliance Scorecard | 🟡 | Renders on sample scorecard. |
| 22 | Exportable Compliance Report (PDF/Excel) | ⛔ | No export. Needed for instructors and for evidence trails. |
| 23 | Expert Validation Interface | ⛔ | No SUS/expert-review capture. Required for Article II. |

### Analytics (7)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 24 | Longitudinal Compliance Tracking | 🟡 | Mock trend data only; needs persistence first. |
| 25 | Cross-Operator Benchmarking | 🟡 | Mock. |
| 26 | Scenario-Type Performance Analysis | 🟡 | Mock. |
| 27 | Most Frequent Violation Patterns | 🟡 | Mock. |
| 28 | Pre/Post Training Improvement Metrics | 🟡 | Mock. |
| 29 | Cohort Gap Analysis (Curriculum Planning) | ⛔ | Not built. |
| 30 | Fleet-Wide Compliance Monitoring | ⛔ | Out of thesis scope (shipping-company feature). |

### Recommendation & Practice (7)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 31 | Gap-to-Learning-Module Mapping | 🟡 | Partial; links exist to the static Learning Module HTML. |
| 32 | Risk-Ranked Training Plan Generation | 🟡 | Renders a sample training plan; not generated from real gaps. |
| 33 | AI Chatbot — Conversational VHF Practice | ⛔ | Practice mode is **scripted**, not an AI chatbot. |
| 34 | Scenario-Based Drill Recommender | 🟡 | Scripted scenarios exist (`scenarios.py`); not risk-driven. |
| 35 | Instructor-Assigned Remediation Pathways | ⛔ | No instructor assignment flow. |
| 36 | Learning Progress Feedback Loop | ⛔ | No progress persistence. |
| 37 | Adaptive Difficulty Scaling | ⛔ | Not built. |

### Access & Governance (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 38 | Role-Based Access Control | ⛔ | Login disabled; single hardcoded admin. |
| 39 | Operator Profile Management | ⛔ | Not built. |
| 40 | Session History & Activity Log | 🟡 | `session_store` keeps history, but wiped on redeploy. |
| 41 | GDPR Data Subject Rights Module | ⛔ | Not built (deletion/export on request). |
| 42 | Research Data Export (Anonymised) | ⛔ | Not built. |

**Summary:** roughly **6 done, ~18 partial/mock, ~18 missing.** The partials are mostly "real UI, fake data" — they become real once (a) detection reaches full coverage of the 36 WP4.4 variables and (b) a database exists to hold sessions over time.

---

## PART B — PRIORITIZED ACTION PLAN

Ordered so that each phase unblocks the next, and so that the two things your thesis is graded on — **Article I (detection accuracy)** and **Article II (dashboard validation)** — have their prerequisites in place in time.

Effort is rough developer-days for someone fluent in the stack; treat as relative sizing, not a quote.

### Phase 1 — Foundation & de-risking (do first) · ~5–8 days
Everything here is a prerequisite for real data and expert validation.

1. **Refactor `app.py` into modules** (~2 d). Split the 2,370-line file into `pages/`, and move the analysis layer into an installable package (`smcp_analysis/`) that can be imported and unit-tested **independently of Streamlit**. This is not cosmetic — Article I needs precision/recall on the analysis layer in isolation, which you cannot cleanly measure while it is fused to the UI.
2. **Add a real database** (~2 d). Move sessions, history, and analytics off ephemeral SQLite/JSON to **Postgres** (Supabase or Neon free tier, EU region). Without this, every redeploy erases your pilot data and no longitudinal/benchmarking function can ever be real.
3. **Re-enable auth + minimal RBAC** (~1–2 d). Two roles to start: `instructor` and `operator/cadet`. Needed before any real recordings touch the system.
4. **Wire the GDPR anonymisation stub into ingest** (~1 d). At minimum: strip/redact obvious PII from transcripts and record a deletion path. This is the honest floor for processing seafarer voice data and directly supports the GDPR/IACS framing in your proposal.

### Phase 2 — The detection engine: 11 rules → full 36-variable coverage (the thesis core) · ~10–15 days
This is the single most important body of work and the evidence base for RQ1.

5. **Complete the rule-based checks** for all structurally-detectable variables (~5 d). Extend `smcp_checker.py` from 11 to cover every variable that is a pattern/structure test (message markers, sentence structure, prowords, unrecommended practices, digit-by-digit, etc.).
6. **Add the semantic layer with SentenceTransformers** (~4–6 d). For the variables that are "does this utterance match/deviate from an SMCP template" (message structure, communication style, ambiguity), compute similarity against your SMCP phrase-template library — exactly the hybrid the proposal describes. Cache embeddings; run on CPU (a VPS handles this fine, Streamlit Cloud's memory limits may not).
7. **Build the annotation-comparison harness** (~3 d). Ingest human-annotated reference sets and output **per-variable and per-theme precision / recall / F1** — this table *is* Article I's result. Add the false-positive/negative review view on top of it.

> Decision to lock with your supervisor: keep the thesis-scoped **transcript-in** contract as the ground truth for accuracy measurement. The 26-filter LLM pipeline from the expanded v2 proposal is a research vision — do **not** put it on the thesis critical path.

### Phase 3 — Real input layer: audio + typed + spoken · ~5–8 days
You asked for all three modes. Design one **Input Router** with three entry points that converge on the same analysis layer:

8. **Typed entry** (~1 d) — a text box where a user types a VHF exchange and gets instant per-utterance compliance feedback. Easiest, and doubles as your demo/testing tool.
9. **Spoken entry (mic)** (~2 d) — `streamlit-mic-recorder` is already in `requirements.txt`. Capture mic audio → chatter.ai ASR → transcript → analysis. Great for live practice.
10. **Audio file upload** (~2–3 d) — real chatter.ai integration: upload WAV/MP3 → send to the ASR service → receive enhanced/diarised transcript → analysis. This needs the chatter.ai service reachable from your host (another reason the VPS matters).
11. **Unify outputs** (~1 d) so all three modes produce the identical session object and feed every downstream page.

### Phase 4 — Risk, recommendation, export · ~6–9 days
12. **Real IALA V-103 mapping table** (~2 d) driving domain mapping, session risk aggregation, and the Variable×Domain heatmap from actual detections instead of mock data.
13. **Risk-ranked training plan from real gaps** (~2 d) — generate the training plan from the session's detected violations, each linked to the correct SMCP template and Learning Module section.
14. **Exportable compliance report (PDF/Excel)** (~2 d) — instructors need something to take away; also your evidence trail.
15. **Expert Validation Interface + SUS capture** (~2–3 d) — in-app screens for experts to (a) score dialogues manually to build ground truth and (b) complete the SUS questionnaire. This *is* Article II's data-collection instrument, so build it before validation sessions.

### Phase 5 — Hosting migration (do once Phase 1–2 are stable) · ~2–4 days
See Part C for the full reasoning. In short: stand up an **EU VPS**, run Streamlit behind Nginx + HTTPS, point a subdomain at it, connect it to the Postgres DB and the chatter.ai service.

### Deferred (post-thesis / v2 vision — explicitly out of critical path)
LLM 26-filter pipeline (LLaMA + LoRA), XR/"Brainy" gamification, Zero-Trust micro-segmentation, Federated Learning, fleet-wide monitoring, adaptive difficulty. Valuable for the expanded proposal and future funding; none are needed to complete the thesis and all add large risk.

---

## PART C — HOSTING DECISION (and where your existing cPanel fits)

**The core constraint:** Streamlit is not a normal web app. It runs a long-lived process and holds a **WebSocket** per user. Typical cPanel shared hosting serves PHP/static/WordPress; its "Setup Python App" runs through Passenger/WSGI (request-response), which **does not support Streamlit's always-on process + websocket model**. So your existing shared cPanel plan cannot host the dashboard itself.

**What your cPanel *is* still useful for:**
- Hosting the **static SMCP Learning Module** (`SMCP_Learning_Module.html`) and the Function Map — they're plain HTML and will serve perfectly from cPanel.
- Acting as the **public domain / front door**: point a subdomain (e.g. `smcp.yourdomain.com`) via DNS or a reverse proxy at the VPS running Streamlit.

**Recommended target (your chosen option 2):**
- A small **EU VPS** (e.g. Hetzner CX22 or DigitalOcean, ~€4–6/mo) running Streamlit behind **Nginx + Let's Encrypt HTTPS**.
- **Postgres** (Supabase/Neon free tier, EU region) for persistence.
- chatter.ai ASR reachable from the same host/network.
- Keeps all seafarer data **in-EU and under your control**, which is exactly what the GDPR / IACS UR E26–E27 framing in your proposal calls for — far more defensible in the thesis than a US-based free tier.

**Interim (until the VPS is set up):** stay on Streamlit Community Cloud but move the database to Supabase now, so you stop losing data. Zero-ops while you build Phases 1–3.

| Option | Fit for Streamlit | Data control (GDPR) | Effort | Verdict |
|--------|-------------------|---------------------|--------|---------|
| Streamlit Community Cloud + Supabase | ✅ | Medium (US infra) | Lowest | **Use now**, during build |
| **EU VPS + Nginx + Postgres** | ✅ | **High (EU, yours)** | Medium | **Target for the pilot** |
| Managed PaaS (Render/Railway/Fly) | ✅ | Medium–High | Low–Med | Good fallback if VPS ops feel heavy |
| **cPanel shared (as app host)** | ⛔ | — | — | **Not viable** for Streamlit |
| cPanel (domain + static Learning Module only) | ✅ (static only) | n/a | Low | **Use for what it's good at** |

---

## Immediate next 3 things I'd do

1. **Move persistence to Postgres** and re-enable auth (Phase 1 items 2–3) — stops data loss and unblocks every analytics function.
2. **Extend detection 11 → 37** with the rules-plus-SentenceTransformers hybrid and build the annotation/F1 harness (Phase 2) — this is your Article I.
3. **Stand up the EU VPS** and repoint a subdomain from your existing cPanel domain (Phase 5) — gets you off ephemeral hosting and into an EU-controlled, GDPR-defensible home.

---

*Open items to confirm with your supervisor: (a) that the thesis holds the transcript-in accuracy contract and treats the LLM 26-filter pipeline as future work; (b) the article-based thesis format; (c) availability of the annotated reference set that Phase 2's F1 measurement depends on.*
