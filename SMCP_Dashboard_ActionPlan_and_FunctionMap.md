# SMCP Compliance Dashboard — Function Map & Prioritized Action Plan

**Prepared for:** Franklin Nyairo
**Target scope:** Full thesis build — 36 variables (risk aspects) across 7 themes, per the canonical WP4.4 Maritime Communication Risk Matrix (`WP4.4 Activity guidelines FINAL.docx.md`, Annex 7.1), rules + SentenceTransformers, IALA V-103 risk stratification, expert (SUS) validation
**Input model:** Three converging paths — typed direct entry, speaker-labelled transcript upload (CSV / Excel / Word / plain text), and audio (WAV / MP3 / mic) transcribed by **self-hosted Whisper ASR**. See Phase 3 for the engine rationale.
**Hosting direction:** Self-managed VPS (EU), with existing cPanel shared hosting used only as domain/front-door or for the static Learning Module
**Date:** July 2026

---

## 0. Where the build stands vs. where the thesis says it should be

The live app is a single Streamlit file (`dashboard/app.py`, ~2,370 lines) on Streamlit Community Cloud. It looks like the thesis vision, but under the hood:

- **Detection is 11 rule-based regex checks**, not 36 variables and not the rules-plus-semantic hybrid the proposal promises. This is the central gap.
- **Those 11 checks run as a linear sequence inside one module**, which is now a second, structural gap: the thesis proposal commits to a graph-node architecture (parallel evaluation, conditional risk routing, per-node accuracy measurement), and the current shape cannot evidence any of those claims. See Phase 2, sub-task 2a.
- **Most pages render mock/sample data** (`data/sample_session.py`) with a fallback pattern; real uploads populate only part of it.
- **No ASR, no SentenceTransformers, no LLM.** The semantic half of the hybrid detection map is not built yet, and the audio upload widget is still a placeholder that accepts a file and reports that transcription is not wired. Whisper is the chosen engine and the path is specified (Phase 3), but not yet implemented.
- **Login and GDPR are disabled** (`authenticated=True`, `gdpr_accepted=True` hardcoded).
- **All data is ephemeral** — SQLite `visitors.db` and session JSON are wiped on every redeploy.

None of this is a criticism of the work — it is a convincing, well-themed prototype shell. The job now is to make the engine real, make the data persist, and put it somewhere you control.

---

## PART A — FUNCTION MAP (≈40 planned functions → build status)

Status key: **✅ Done** (works on real data) · **🟡 Partial** (UI exists but runs on mock data, or only partially wired) · **⛔ Missing** (not built).

### Ingestion (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 1 | Audio File Upload & Whisper Transcription | 🟡 | Upload widget accepts WAV/MP3 and returns a "not wired yet" notice. **Engine chosen: self-hosted Whisper** (Phase 3). Mic recorder library already in `requirements.txt` but unused. |
| 2 | Enhanced Transcript Import (CSV/Excel/Word/Text) | ✅ | Works — `test_transcript.csv`, the sample Excel files, DOCX, and plain-text transcripts are analysed on upload. This is the thesis input path. |
| 3 | Session Metadata Tagging | ✅ | Operator ID, date, scenario captured via the upload form. |
| 4 | Data Quality Validation | 🟡 | Minimal; no schema/quality checks on incoming transcripts. |
| 5 | GDPR Anonymisation Layer | ⛔ | Disabled. No PII redaction or anonymisation on ingest. |

### Detection (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 6 | 36-Variable SMCP Compliance Detection | 🟡 | **Only 11 rules implemented, covering 18 of the 36 WP4.4 risk aspects** (several only partially/weakly, see `Variable_Coverage_Tracker.md`) in `smcp_checker.py`. Core gap. Also still **linear, not graph-node** — target shape is 36 independent nodes over a shared state (Phase 2, sub-task 2a). |
| 7 | 7-Theme Classification | 🟡 | Themes exist as labels; not all 7 have real detectors. |
| 8 | Per-Utterance Confidence Scoring | 🟡 | Present in sample data; not produced by a real model. |
| 9 | Human Annotation Comparison | ⛔ | No annotation ingest or comparison. **Rescoped 2026-08-18** — no longer an Article I requirement (statistical accuracy is out of thesis scope). Retained as internal regression tooling and as the mechanism behind Function #23's expert review. |
| 10 | False Positive / Negative Flagging | ⛔ | No review/flagging workflow. |

### Risk (5)
| # | Function | Status | Notes |
|---|----------|--------|-------|
| 11 | Risk Tier Assignment (Critical/High/Advisory) | 🟡 | Rules carry tiers, but only for the 11 implemented checks — and tier is a *label read after scoring*, not a routing decision. Target shape is a conditional graph edge that bypasses aggregation on Critical (Phase 4, sub-task 12a). |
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

Ordered so that each phase unblocks the next, and so that the two things your thesis is graded on — **Article I (architectural feasibility: coverage, latency, structured output)** and **Article II (dashboard + expert validation of operational validity)** — have their prerequisites in place in time.

Effort is rough developer-days for someone fluent in the stack; treat as relative sizing, not a quote.

### Phase 1 — Foundation & de-risking (do first) · ~5–8 days
Everything here is a prerequisite for real data and expert validation.

1. **Refactor `app.py` into modules** (~2 d). Split the 2,370-line file into `pages/`, and move the analysis layer into an installable package (`smcp_analysis/`) that can be imported and unit-tested **independently of Streamlit**. This is not cosmetic — Article I's coverage and latency benchmarks must be measured on the analysis layer in isolation, which you cannot do cleanly while it is fused to the UI. Decoupling the engine from Streamlit is also what lets it run as a standalone async service (see §1.6 and Phase 2 item 7).
2. **Add a real database** (~2 d). Move sessions, history, and analytics off ephemeral SQLite/JSON to **Postgres** (Supabase or Neon free tier, EU region). Without this, every redeploy erases your pilot data and no longitudinal/benchmarking function can ever be real.
3. **Re-enable auth + minimal RBAC** (~1–2 d). Two roles to start: `instructor` and `operator/cadet`. Needed before any real recordings touch the system.
4. **Wire the GDPR anonymisation stub into ingest** (~1 d). At minimum: strip/redact obvious PII from transcripts and record a deletion path. This is the honest floor for processing seafarer voice data and directly supports the GDPR/IACS framing in your proposal.

#### 1.6. Define Graph State Schema (~1 d) — **do this before any rule work**

Nothing in Phase 2 can be built cleanly until the object that flows between nodes is fixed. Define a strict Pydantic `SessionState` as the single immutable contract passed between graph nodes:

```python
class VariableHit(BaseModel):
    hit: bool                      # did the variable fire (i.e. non-compliance detected)
    confidence: float              # 1.0 for deterministic regex; cosine score for semantic
    utterance_id: str              # which utterance triggered it
    method_used: Literal["regex", "sentence_transformer"]
    evidence: str | None = None    # matched span or nearest SMCP template

class SessionState(BaseModel):
    session_id: str
    raw_text: str
    diarized_speakers: list[Utterance]
    session_metadata: SessionMetadata          # operator (pseudonymised), scenario, date, channel
    signal_quality: SignalQuality | None       # written by the Signal Quality Gate
    per_variable_hits: dict[str, VariableHit]  # var_id -> result; the fan-in target
    aggregated_risk_tier: Literal["critical", "high", "advisory", "clear"] | None
    master_metrics: MasterMetrics | None       # FA, IA, UQ, LC, CA
    is_critical_alert: bool = False            # set by the Conditional Risk Router
    branch_trace: list[str] = []               # which edges were taken — the audit surface
    recommendations: list[Recommendation] = []
```

Three rules that make this worth the day it costs:

- **Nodes never mutate State in place.** A node returns a partial update; the reducer merges it. This is what makes concurrent execution safe and replay possible.
- **`per_variable_hits` needs a deterministic reducer** — append then sort by `(utterance_id, var_id)`. Without it, 36 concurrent writers produce run-to-run ordering variation and every diff looks like a regression.
- **`branch_trace` is not a debugging nicety.** It is the field that lets a session record answer "why was this escalated, or why wasn't it" — which is what §6's audit-trail claim rests on, and what the Article II expert protocol will interrogate.

### Phase 2 — The detection engine: 11 rules → full 36-variable coverage (the thesis core) · ~13–19 days
This is the single most important body of work and the evidence base for RQ1.

#### 2a. Refactor Detection to Parallel Graph Nodes (~3–4 d) — **do this before items 5–7**

This is a prerequisite, not a parallel workstream. Expanding from 11 to 36 rules inside the current linear evaluator would multiply the cost of the refactor by roughly three, and would produce an evaluator whose per-variable behaviour, timing, and failure modes cannot be observed in isolation — which is precisely what Article I's feasibility claim rests on.

**What changes.** `smcp_analysis/checker.py` is decomposed into **36 independent callables**, one per canonical WP4.4 risk variable, each in its own module under `smcp_analysis/nodes/`. Every node has the identical signature and contract:

```python
def v_1_1(state: SessionState) -> dict:
    """Reads state.utterances; returns a partial state update. Nothing else."""
    return {"detections": [...]}   # merged by reducer, never assigned wholesale
```

The rules of the contract are:

- A node **reads** from State and **writes back** a partial update. It never mutates State in place, never writes to a channel it does not own, and never imports another node.
- No shared mutable module-level globals. Compiled patterns are module constants; anything stateful lives in State.
- A node that finds nothing returns an empty update. Absence of detection is not an error condition.

**Supporting scaffolding.**

- `smcp_analysis/state.py` — the typed `SessionState` (transcript, utterances, detections, scores, tier, branch trace) with an **append-and-sort reducer** on the `detections` channel. The sort key (utterance index, variable ID) must be explicit: without it, concurrent node completion produces run-to-run ordering variation and the eval harness will report spurious diffs between identical runs.
- `smcp_analysis/registry.py` — variable ID → node callable. Single source of truth for "how many variables are actually implemented", replacing the current hand-maintained counts.
- `smcp_analysis/graph.py` — builds the graph: ingest node → fan-out to all registered variable nodes → fan-in → scoring. Concurrency via a thread pool for the pattern-based nodes; the embedding-based nodes must share **one** batched encoder pass rather than each loading the model, or the parallelism gain is lost to 36 model initialisations.

**Definition of done.**

1. `pytest` asserts the registry resolves and each registered node is invocable in isolation against a single-utterance fixture, with no graph and no Streamlit import.
2. Running the full graph over the existing corpus reproduces the current 11 rules' detections exactly — this refactor changes structure, not behaviour, and must be provably behaviour-preserving before any new rule is added.
3. Two consecutive full-corpus runs produce byte-identical detection output (proves the reducer's ordering is deterministic).
4. Per-node timing is logged, so the latency argument in the thesis proposal's §5 architecture subsection can be evidenced with measured T_seq vs. T_graph figures rather than asserted.

**Why this unblocks the rest of Phase 2.** Items 5–7 all become additive rather than invasive: completing the structural rules (item 5) is registering nodes; the SentenceTransformers layer (item 6) is a class of nodes sharing a batched encoder; and parallel batch execution (item 7) is a property of the graph rather than something retrofitted into a loop. Per-node timing and per-node structural validation fall out of the node contract instead of requiring a separate extraction path through a monolith.

5. **Build out the 36 nodes — not 25 more regexes** (~5–7 d). The expansion from 11 to 36 is *not* "add 25 more branches to a monolithic `checker.py` function". Each variable becomes a distinct graph node in its own module under `smcp_analysis/nodes/`, registered against the registry. Structurally-detectable variables (message markers, sentence structure, prowords, unrecommended practices, digit-by-digit) get regex/lexical nodes.
6. **Implement the Hybrid Map (Option A)** (~4–6 d). Each node's detection method is **pre-configured in a config file, not hard-coded** — `smcp_analysis/config/variable_methods.yaml`, one entry per variable:

   ```yaml
   V1.1:  { method: regex,                pattern_set: message_markers }
   V5.3:  { method: regex,                pattern_set: digit_by_digit }
   V4.3:  { method: sentence_transformer, template_set: ambiguity,      threshold: 0.62 }
   V3.1:  { method: sentence_transformer, template_set: nav_intent,     threshold: 0.58 }
   ```

   Keeping the mapping in configuration rather than code makes it a reviewable research artefact — a reader of Article I can see at a glance which variables were treated as lexical and which as semantic, and a variable can be reassigned between methods without touching the graph. Semantic nodes compute similarity against the curated SMCP phrase-template library; they must share **one** batched encoder pass, or 36 model initialisations eat the concurrency gain. CPU is fine (a VPS handles this; Streamlit Cloud's memory limits may not).

7. **Parallel batch execution: fan-out / fan-in** (~2–3 d). The graph's first step after ingestion is to fan out to all 36 nodes concurrently via `asyncio.gather`, then fan in to a `Consensus_And_Categorization` node that merges results into `per_variable_hits` and assigns WP4.4 themes. Requirements:
   - All 36 launch concurrently; the fan-in waits on the full set.
   - A node that raises must not abort the batch — capture the exception into that variable's slot as an explicit error state and continue. One broken regex should degrade one variable, not the session.
   - Merge order must be deterministic (append-and-sort, per §1.6).
   - Log per-node wall-clock time on every run. **These timings are a primary Article I result**, not diagnostics.

> **Validation posture for Phase 2 — read this before building the harness you don't need.**
>
> Detection nodes in this phase are validated **operationally**, not statistically. The questions are: do all 36 nodes execute without crashing on real transcripts? Does each return a structurally valid `VariableHit`? Does the fan-in produce a complete `per_variable_hits` map with no silently missing keys? Is the run deterministic across repeats? What is the measured latency, sequential versus parallel?
>
> **Precision/recall/F1 against the human-annotated corpus is explicitly out of scope for the thesis claim** (decision recorded 2026-08-18). Accuracy is instead assessed as *operational validity* through expert qualitative review — SUS plus thematic analysis — in Article II. See `HANDOVER.md` §7 for the full rationale and the residual risk this carries.
>
> This does **not** mean deleting `eval_harness_holdout.py` or discarding the existing F1 figures. They remain valuable as internal engineering regression signal — they tell you when a rule change made things worse — and they are legitimate supporting evidence in an appendix. What changes is that they are no longer the headline result the thesis is graded on, so the corpus is no longer a blocking dependency for Article I.
>
> Also unchanged: the 26-filter LLM pipeline from the v2 proposal stays off the critical path, now formally designated a future extension to be added as a Semantic Arbiter node (v2 proposal §5.2, "Scope boundary").

### Phase 3 — Real input layer: typed + transcript + audio via Whisper · ~7–10 days

**ASR engine: OpenAI Whisper, self-hosted** (decision 2026-08-23, superseding the transcript-only
delimitation briefly recorded earlier the same day). Three reasons: **open weights under an MIT licence**,
so there is no per-minute API cost as the corpus grows, no rate limit in the batch path, and no
reproducibility problem for a reviewer who must re-run the pipeline after submission; **robustness on the
conditions VHF actually presents** — trained on ~680k hours of diverse multilingual audio, it degrades
gracefully on noise, accent and code-switching rather than failing sharply, which makes it a strong base for
maritime domain adaptation (Jatta, 2024; Nakilcioglu et al., 2023); and **self-hostability**, so seafarer
audio never leaves EU infrastructure — which is what makes the GDPR position architectural rather than
aspirational, and is consistent with the EU VPS in Phase 5.

Design one **Input Router** node with three entry points converging on the same analysis layer:

8. **Typed entry** (~1 d) — a text box where a user types a VHF exchange and gets instant per-utterance compliance feedback. Easiest, and doubles as your demo/testing tool.
9. **Transcript file upload** (~2 d) — upload CSV / Excel / Word / plain-text files that already contain speaker-labelled utterances (`VESSEL:` / `VTS -` convention, parsed by `smcp_analysis/text_parsing.py`). Parse, normalise, and analyse. Already partially built; this task hardens schema validation and error reporting.
10. **Audio ingestion via Whisper** (~3–5 d) — WAV/MP3 upload and mic capture (`streamlit-mic-recorder`, already in `requirements.txt`) → local Whisper inference → speaker diarisation → the same speaker-labelled transcript contract the other two paths produce. Run Whisper as a **separate local service**, not in the Streamlit process: transcription is slow and CPU/GPU-bound, and blocking the UI thread on it will make the whole app feel broken.
11. **Unify outputs** (~1 d) so all three modes produce the identical session object and feed every downstream page.

> **Keep the ASR layer outside the compliance graph.** Whisper is pre-processing, not a graph node. The
> 36-node graph is evaluated on *fixed transcripts*, so the coverage, latency and determinism figures that
> Article I reports are not confounded by ASR word-error rate. Audio is built and demonstrated; ASR accuracy
> is measured as a property of the ASR layer, separately. The test of the boundary: the graph must not be
> able to tell whether an utterance was typed, uploaded, or transcribed.

### Phase 4 — Risk, recommendation, export · ~7–11 days

#### 12a. Re-implement Risk Tier Assignment as a Conditional Edge (~1–2 d) — **before the dashboard renders**

Function #11 (Risk Tier Assignment) is currently a tier label attached to each rule and read by the UI after scoring. Under the graph architecture it must instead be a **conditional edge evaluated after fan-in and before the scoring node**, so that tier determines *control flow*, not merely presentation.

- **Critical** → route directly to a terminal alert state. Composite aggregation is bypassed entirely; the dashboard renders the alert, not a score. This is what stops a Mayday-prefix omission from being averaged into an unremarkable 84%.
- **High** → proceed to aggregation, but carry a priority flag through to the session summary.
- **Advisory** → proceed to aggregation normally.

The routing predicate lives in `smcp_analysis/router.py`, is a pure function of the merged detection set, and is unit-tested against synthetic detection sets independently of the detection nodes. The branch taken is written into State so the session record shows *why* a session was escalated — required for the evidence trail and for Function #15 (Critical Violation Alert System), which becomes a real alerting path rather than a visual treatment.

Ordering note: this must land before items 12–14, since the IALA mapping, the risk-ranked training plan, and the exported report all consume the tier decision.

12. **Real IALA V-103 mapping table** (~2 d) driving domain mapping, session risk aggregation, and the Variable×Domain heatmap from actual detections instead of mock data.
13. **Remediation Linker: prerequisite-DAG traversal, not a sorted gap list** (~3 d). Recommendations are generated by traversing a directed acyclic graph of prerequisite relations among the 36 variables — a distinct sub-graph that runs *after* risk categorisation, not a ranking applied to the raw violation list.

    The pedagogical reason: SMCP competence is cumulative. Ranking failures by risk tier alone will routinely send a trainee to the most consequential gap rather than the most tractable one — telling someone who cannot construct a correctly marked message to work on advanced intention signalling. The DAG encodes the dependencies explicitly (V3.4 Intention ← V1.1 Message Marker; read-back/acknowledgement ← proword competence; and so on).

    Traversal logic: for each detected failure, walk its prerequisite chain. If a prerequisite is *also* failing, override the surface recommendation and route to the foundational module first. Each recommendation links to the correct SMCP phrase template and the corresponding section of the static Learning Module HTML.

    Build notes: hold the edge list in `smcp_analysis/config/prerequisites.yaml` (same reviewability argument as the method map); **validate acyclicity at load time and fail loudly** — a cycle admits no valid ordering and is a taxonomy specification error, not a runtime condition to swallow; cap traversal depth so a long chain doesn't bury the actual finding.
14. **Exportable compliance report (PDF/Excel)** (~2 d) — instructors need something to take away; also your evidence trail.
15. **Expert Validation Interface + SUS capture** (~2–3 d) — in-app screens for experts to (a) score dialogues manually to build ground truth and (b) complete the SUS questionnaire. This *is* Article II's data-collection instrument, so build it before validation sessions.

### Phase 5 — Hosting migration (do once Phase 1–2 are stable) · ~2–4 days
See Part C for the full reasoning. In short: stand up an **EU VPS**, run Streamlit behind Nginx + HTTPS, point a subdomain at it, connect it to the Postgres DB, and run **Whisper inference locally on the same host** so audio never leaves EU infrastructure. Size the VPS for Whisper, not for Streamlit — transcription is the resource-hungry component, and a box adequate for the dashboard alone will not be adequate once ASR lands.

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

1. **Refactor detection into graph nodes** (Phase 2, sub-task 2a) — 3–4 days now versus roughly three times that after 25 more rules have been written into the linear shape. It is also the prerequisite for everything Article I actually claims — 36-variable coverage, measured parallel latency, and structured risk-categorised output — and for the conditional-routing argument the proposal now makes.
2. **Move persistence to Postgres** and re-enable auth (Phase 1 items 2–3) — stops data loss and unblocks every analytics function.
3. **Extend detection 11 → 36** as configured hybrid nodes and wire the `asyncio.gather` fan-out (Phase 2 items 5–7) — this is your Article I. Additive once 1.6 and 2a are done.

Then Phase 5: **stand up the EU VPS** and repoint a subdomain from your existing cPanel domain — gets you off ephemeral hosting and into an EU-controlled, GDPR-defensible home.

---

*Open items to confirm with your supervisor: (a) **the 2026-08-18 rescoping of Article I** from statistical accuracy to architectural feasibility — coverage, latency, and structured output, with operational validity assessed by expert review in Article II. This is the single most consequential open item on the list and should be confirmed explicitly, not assumed; (b) that the LLM 26-filter pipeline and Federated Learning are accepted as future extensions rather than thesis deliverables; (c) the article-based thesis format; (d) whether the existing corpus F1 figures should appear as an appendix in Article I as supporting engineering evidence, or be held back entirely.*
