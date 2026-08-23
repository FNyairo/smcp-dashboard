# SMCP Dashboard — Two-Increment Plan: MVP → Fully Functional

**Prepared for:** Franklin Nyairo
**Date:** July 2026
**Relationship to existing docs:** sits between `SMCP_Dashboard_MVP_Scope.md` (the frozen 3-rule MVP) and `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` (the full 5-phase build). It sequences the full build into exactly two increments, each ending with something demonstrably working and each mapped to one thesis article.

---

## Starting point (verified 2026-07-05)

- **MVP** (`mvp/app.py`, 437 lines): 3-page Streamlit demo calling the real engine (`dashboard/analysis/smcp_checker.py`), filtered to V1.1 / V2.1 / V4.3. No persistence.
- **Full prototype** (`dashboard/app.py`, 2,488 lines): 11 rules, most pages on mock data, auth/GDPR disabled, ephemeral storage.
- **Evaluation** (`eval_results_real_after_fix.csv`, 2,238-turn corpus): V1.1 F1 0.995, V4.3 0.972, V2.1 0.791; V4.2 0.264, V3.1 0.226; V1.2 / V2.5 / V2.7 / V5.2 / V5.3 weak or ~0. Micro-F1 0.589.

**Superseded 2026-07-11** (kept above as a historical snapshot, not edited in place): MVP is now 4 pages / 5 rules (V1.1, V2.1, V4.3, V4.2, V3.1) with persistence, a CSV upload tab, and two borrowed visuals (Session Timeline, Violation Detail Table) — see Backlog items B1a and this file's row above. `dashboard/app.py`'s This Session tab lost the "Top Compliance Gaps" widget (B5). See `HANDOVER.md` for the current state.

---

## Increment 1 — Make the analysis real (≈3.5 weeks)

**Goal:** every number on screen comes from real detection on real, persisted data. **Delivers Article I.**

### Engine (the core work)
1. Extract `smcp_checker.py` into a standalone `smcp_analysis/` package, unit-testable without Streamlit. *(Started 2026-07-05.)*
1b. **Restructure that package as a graph, not a script** (added 2026-08-18, ≈3–4 days). Each compliance variable becomes an independent node reading a shared typed `SessionState` and returning only its own partial update; `state.py` (state + deterministic append-and-sort reducer on the detections channel), `registry.py` (variable ID → node), `graph.py` (ingest → fan-out → fan-in → route → score). **This gates items 2–4**, and the ordering is not negotiable: writing 25 more rules into the linear shape first triples the eventual refactor and blocks the per-variable measurement item 5 depends on. Acceptance: the existing 11 rules produce *identical* detections before and after, and two consecutive full-corpus runs are byte-identical. Full spec in `SMCP_Dashboard_ActionPlan_and_FunctionMap.md`, Phase 2 sub-task 2a.
2. Extend rules from 11 → all structurally detectable variables (prowords, digit-by-digit, sentence structure, markers) — **as node registrations**, so each new variable is an added file rather than an edit to a shared evaluator.
3. Fix V1.2 properly — exchange-position context (opening turn vs. continuation), not regex. F1 0.005 → target ≥ 0.7.
4. Add the SentenceTransformer semantic layer for template-match variables (the rules+semantic hybrid the proposal promises). CPU is fine. As a class of nodes sharing **one** batched encoder pass — 36 nodes each loading the model would erase the parallelism gain from 1b.
5. Lock the eval harness: hold out ~20% of the corpus, produce the per-variable P/R/F1 table on data never tuned against. **That table is Article I.** With 1b done this runs node-by-node against fixtures rather than by extracting per-rule numbers out of a composite evaluator. Log per-node timing in the same run: measured T_seq vs. T_graph is the evidence for the latency claim the thesis proposal now makes in §5.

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
2. Transcript file upload — CSV / Excel / Word / plain text containing
   speaker-labelled utterances, parsed by `smcp_analysis/text_parsing.py`.
3. Audio upload / mic capture → **self-hosted Whisper ASR** → diarisation →
   the same speaker-labelled transcript contract as door 2.

**ASR engine: Whisper** (decision 2026-08-23). Open weights under an MIT
licence — no per-minute API cost as the corpus grows, and a reviewer can
re-run the pipeline after submission. Robust on the noise, accent variation
and code-switching that characterise VHF, so it is a strong base for maritime
domain adaptation. Self-hostable, so seafarer audio stays on EU infrastructure
and the GDPR position is architectural rather than aspirational.

Door 3 also unlocks **speaker recognition** in the true sense — identifying
*who* is talking from the voice signal itself (diarisation). That is distinct
from the lightweight text-label parsing doors 1 and 2 use, which only reads a
"VESSEL:" label a human already typed. See Backlog row B2.

> **Whisper sits outside the compliance graph.** All three doors converge on
> one session object, and the 36-node graph is evaluated on *fixed transcripts*
> so that Article I's coverage, latency and determinism figures are not
> confounded by ASR word-error rate. ASR accuracy is measured separately, as a
> property of the ASR layer.
All three converge on the identical session object.

### Real outputs
3b. **Risk tier as a conditional edge, not a label** (added 2026-08-18, ≈1–2 days). Tier assignment moves out of the UI layer and into the graph: after fan-in and *before* aggregation, a routing predicate in `smcp_analysis/router.py` sends Critical detections straight to a terminal alert state (bypassing the composite score entirely), passes High through to aggregation with a priority flag, and aggregates Advisory normally. This is what stops a missed Mayday prefix from being averaged into an unremarkable session percentage. Must land **before** items 4–6, which all consume the tier decision. Unit-tested against synthetic detection sets, independently of detection accuracy.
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
| B1 | Text-label speaker parsing on transcript ingest | **Done (2026-07-10); moved to shared module (2026-07-11)** | `split_speaker_label()` now lives in `smcp_analysis/text_parsing.py` (was a private `dashboard/app.py` function) so `mvp/app.py` can use the exact same parser instead of duplicating the regex — see B1a below. Reads an explicit "VESSEL:" / "STATION VTS -" label already written at the start of a line and splits it into `speaker` + `utterance`. Applied to DOCX upload (which previously discarded speaker entirely) and as a safety-net fallback for any CSV/XLSX row with an empty speaker cell. This is plain text parsing, not AI — it does not infer who is speaking from wording or tone, only from a label that's already there. |
| B1a | Borrow speaker parser + CSV upload + Violation Detail Table + Session Timeline chart into the MVP | **Done (2026-07-11)** | HANDOVER.md §5 item 3. All four were flagged as safe, low-risk additions that don't break the MVP's frozen 3–5 rule scope. `mvp/app.py` now has a third "Upload CSV" tab (same speaker/timestamp/utterance column convention as the dashboard's Upload Session page), a Violation Detail Table, and a Session Timeline chart (`plotly`, the MVP's first chart-based visual — everything else on that page is HTML/CSS). Added `pandas`/`plotly` to the MVP's own "how to run" pip line accordingly. |
| B2 | Real speaker recognition from audio (Module 4) | Planned — Increment 2, Input router door 3 | Identifying who is talking directly from the voice signal (diarisation), once Whisper-based audio ingestion is wired in. Cannot be built against text-only input; tracked as part of the audio work, not a separate increment. |
| B3 | Emotion detection (Module 5) | Deferred — future research | See "Explicitly deferred" above. Separate project scope from this thesis. |
| B4 | Held-out eval harness (Increment 1, engine item 5) | **Built and smoke-tested (2026-07-11)** | `dashboard/eval_harness_holdout.py` — reproducible seeded 80/20 train/holdout split, scores each slice, writes `eval_results_holdout.csv`. Ran successfully against the 397-turn `maritime_vhf_corpus.xlsx` present in this project folder (saved as `eval_results_holdout_SMOKETEST_397turns.csv` so it isn't mistaken for the real numbers). **Still needed:** run it against the full 2,238-turn `maritime_vhf_corpus_full.xlsx` (not currently in this project folder — likely only on Franklin's machine) to get the actual Article I holdout table. See the script's own docstring for two caveats: (1) which corpus file it actually used is always printed at the top of its output, and (2) this still isn't a true ML-sense blind test since the rules were tuned by inspecting this same corpus. |
| B5 | Removed "Top Compliance Gaps" widget (HANDOVER.md §5 item 4) | **Done (2026-07-11)** | Dropped from the main dashboard's This Session tab — duplicated the Violation Detail Table (row-level) and Compliance Heatmap (aggregate-level) without adding new information. Heatmap now runs full width in that slot. |
| B7 | Rule-noise fix: V2.7 polarity + V4.2 politeness lexicon | **Done (2026-07-27)** | Both rules were wrong, not just weak. V2.7 had **inverted polarity** — it flagged the *absence* of an intention marker, while its mapped corpus variable `modal_verbs` is coded Expected=0 throughout (violated when a modal is *present*) — and used the wrong lexicon: F1 0.133 → 0.983, 154 FP → 2. V4.2 never checked forms of politeness, which are **150 of its 152 gold violations**: F1 0.206 → 0.930, recall 0.120 → 0.933. Engine MICRO F1 0.615 → 0.825; held-out delta −0.01 (train 0.827 / holdout 0.816), so it generalises. **All figures are on the 397-turn subset corpus — must be re-measured on `maritime_vhf_corpus_full.xlsx` before citing (see B4).** Method worth reusing: classify each corpus variable as REQUIRED (Expected=1) vs DISCOURAGED (Expected=0) and check the rule's polarity agrees — scoring alone cannot detect a polarity error. Also added `smcp_analysis/test_checker_rules.py`, the project's first tests (9 regression tests on both fixed rules). Full write-up in `Variable_Coverage_Tracker.md`. |
| B8 | Exchange-level analysis (per-exchange instead of per-turn) | **Not started — candidate for next engineering pass** | Promoted out of B6 as a distinct item on 2026-07-27. The engine sees one turn at a time, which is the shared root cause behind V1.2 (needs "is this the opening turn?"), Over/Out (#3–4), read-back pairs (#23–24) and completeness-of-communication (#36). One structural change unlocks ~6 canonical variables, versus one variable per additional regex — likely better value than further lexical rules, and should be weighed against the semantic layer before either is started. |
| B9 | Graph-node refactor of the detection engine (Increment 1, engine item 1b) | **Not started — now gates B6 and B8** | Added 2026-08-18 following the decision to adopt graph engineering as the thesis's architectural pattern. Decomposes `smcp_analysis/checker.py` into one independent node per compliance variable over a shared typed `SessionState`, with a deterministic reducer, a node registry, and a conditional risk-routing edge. Three reasons it goes first: (1) **latency** — parallel node execution costs the slowest variable, not the sum of all 36, which is the difference between a verdict that can inform a VTS intervention and one that arrives after it; (2) **measurability** — per-variable P/R/F1 for Article I is trivial when each variable is an isolable callable and awkward when 36 rules share one evaluator's intermediate state; (3) **cost of delay** — 3–4 days at 11 rules, roughly triple that at 36, plus the wasted work of writing 25 rules into a shape that then has to be undone. Now a stated architectural commitment in `ThesisProposal_SMCP_Dashboard_Nyairo_2026_v5.docx` §5 and both conference abstracts, so the code has to be able to evidence it. **Acceptance: existing 11 rules produce identical detections pre/post, and two consecutive full-corpus runs are byte-identical.** Interacts usefully with the sandbox staleness quirk — it is almost entirely new-file creation, which is the one thing bash reads reliably (see `HANDOVER.md` §6). |
| B6 | Rule coverage expansion, V1.2 exchange-position fix, SentenceTransformer semantic layer (Increment 1, engine items 2–4) | **Not started — blocked by B9** | Deliberately not attempted 2026-07-11 — each is a substantial, multi-session engineering/research undertaking in its own right (see the Increment 1 section above), and rushing changes to the evaluated engine risks introducing unverified regressions. Needs prioritization with Franklin before starting. |


