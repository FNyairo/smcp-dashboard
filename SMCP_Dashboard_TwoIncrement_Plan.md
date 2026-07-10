# SMCP Dashboard — Two-Increment Plan: MVP → Fully Functional

**Prepared for:** Franklin Nyairo
**Date:** July 2026
**Relationship to existing docs:** sits between `SMCP_Dashboard_MVP_Scope.md` (the frozen 3-rule MVP) and `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` (the full 5-phase build). It sequences the full build into exactly two increments, each ending with something demonstrably working and each mapped to one thesis article.

---

## Starting point (verified 2026-07-05)

- **MVP** (`mvp/app.py`, 437 lines): 3-page Streamlit demo calling the real engine (`dashboard/analysis/smcp_checker.py`), filtered to V1.1 / V2.1 / V4.3. No persistence.
- **Full prototype** (`dashboard/app.py`, 2,488 lines): 11 rules, most pages on mock data, auth/GDPR disabled, ephemeral storage.
- **Evaluation** (`eval_results_real_after_fix.csv`, 2,238-turn corpus): V1.1 F1 0.995, V4.3 0.972, V2.1 0.791; V4.2 0.264, V3.1 0.226; V1.2 / V2.5 / V2.7 / V5.2 / V5.3 weak or ~0. Micro-F1 0.589.

---

## Increment 1 — Make the analysis real (≈3 weeks)

**Goal:** every number on screen comes from real detection on real, persisted data. **Delivers Article I.**

### Engine (the core work)
1. Extract `smcp_checker.py` into a standalone `smcp_analysis/` package, unit-testable without Streamlit. *(Started 2026-07-05.)*
2. Extend rules from 11 → all structurally detectable variables (prowords, digit-by-digit, sentence structure, markers).
3. Fix V1.2 properly — exchange-position context (opening turn vs. continuation), not regex. F1 0.005 → target ≥ 0.7.
4. Add the SentenceTransformer semantic layer for template-match variables (the rules+semantic hybrid the proposal promises). CPU is fine.
5. Lock the eval harness: hold out ~20% of the corpus, produce the per-variable P/R/F1 table on data never tuned against. **That table is Article I.**

### Foundation (unblocks everything in Increment 2)
6. **Supabase Postgres (EU region)** replacing ephemeral SQLite/JSON — sessions stop being wiped. *(Wired into the MVP already, with a local SQLite fallback for offline testing — started 2026-07-05.)*
7. Re-enable auth with two roles (instructor / cadet); wire the GDPR anonymization stub into ingest. *(Done 2026-07-05: real Supabase Auth login gating the MVP, `profiles` table + RLS scoping sessions to their owner or instructors, operator IDs one-way pseudonymized before storage. Account creation is instructor-provisioned — see `ACCOUNTS.md`.)*
8. Port the MVP's clean 3-page flow into the main dashboard; replace mock-data pages with the real engine + DB. Delete `sample_session.py` fallbacks as each page goes real.

**Done when:** fresh transcript upload → real detection across the expanded variable set → session persisted in Supabase → reproducible held-out F1 table with ≥3 variables at F1 ≥ 0.75 plus new ones.

---

## Increment 2 — Complete the product (≈2.5 weeks)

**Goal:** all three input modes, real risk/recommendation outputs, validation instrument, EU hosting. **Delivers Article II.**

### Input router (one pipeline, three doors)
1. Typed entry (essentially done in MVP).
2. Mic via `streamlit-mic-recorder`.
3. Real audio upload → chatter.ai ASR, including **speaker recognition**
   (Module 4 in the client/pipeline architecture diagram — identifying
   *who* is talking from the audio itself, e.g. vessel vs. VTS). This is
   distinct from the lightweight text-label parsing added ahead of this
   step (see Backlog, below) — that only reads a "VESSEL:" label a human
   already typed; this is real diarization on the voice signal, and only
   becomes possible once real audio input exists.
All three converge on the identical session object.

### Real outputs
4. Actual IALA V-103 mapping table driving domain mapping, risk aggregation, and the Variable×Domain heatmap.
5. Training plan generated from the session's real gaps, linked to Learning Module sections.
6. PDF/Excel compliance report export.

### Validation + hosting
7. Expert validation interface + SUS questionnaire capture in-app — build **before** scheduling expert sessions (it is Article II's data-collection instrument).
8. EU VPS (Hetzner ~€5/mo), Nginx + HTTPS, subdomain from cPanel; Learning Module stays static on cPanel. Longitudinal analytics light up automatically from the accumulated Supabase sessions.

**Done when:** an instructor logs in, a cadet speaks into the mic or uploads audio, gets a real exportable compliance report, and an expert can complete a SUS review — all on EU infrastructure.

---

## Explicitly deferred (post-thesis)

LLM 26-filter pipeline, XR/gamification, adaptive difficulty, fleet-wide monitoring — as per the Action Plan's deferred list.

**Emotion detection** (Module 5 in the client/pipeline architecture diagram
— flagged there as exploratory/not-yet-built) is added to this deferred
list as of 2026-07-10. It is a distinct, separate research direction from
this thesis's scope (compliance/rule checking), not a natural extension of
it, and would need its own evaluation methodology (labelled emotional
speech data, a model choice, and a validation study) before it could be
folded into the dashboard. Worth naming as a future research possibility,
not committing to.

## Sequencing logic

Increment 1 front-loads the two hard dependencies (real engine, real DB) that every "partial/mock" function in the Function Map is waiting on. Increment 2 is then mostly wiring, not invention.

---

## Backlog / Work Plan (added 2026-07-10)

Small, discrete items that don't belong inside the two increments above but
are worth tracking so they don't get lost. Ordered by what unblocks
practice/testing soonest.

| # | Item | Status | Notes |
|---|------|--------|-------|
| B1 | Text-label speaker parsing on transcript ingest | **Done (2026-07-10)** | `_split_speaker_label()` in `dashboard/app.py`. Reads an explicit "VESSEL:" / "STATION VTS -" label already written at the start of a line and splits it into `speaker` + `utterance`. Applied to DOCX upload (which previously discarded speaker entirely) and as a safety-net fallback for any CSV/XLSX row with an empty speaker cell. This is plain text parsing, not AI — it does not infer who is speaking from wording or tone, only from a label that's already there. |
| B2 | Real speaker recognition from audio (Module 4) | Planned — part of Increment 2, Input router step 3 | Identifying who is talking directly from the voice signal (diarization), once real audio upload / ASR (chatter.ai) is wired in. Cannot be built against text-only input; tracked as part of the existing audio work, not a new increment. |
| B3 | Emotion detection (Module 5) | Deferred — future research | See "Explicitly deferred" above. Separate project scope from this thesis. |


