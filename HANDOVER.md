# SMCP Compliance Dashboard — Handover Note

**Prepared for:** Franklin Nyairo
**Date:** 2026-08-23 (see §3e — deck notes finalised, file-lock status; prior passes: 2026-08-18 third pass §3d — conference deck; 2026-08-18 second pass §3c — full graph specification + **Article I validation rescoping**; 2026-08-18 first pass §3b; 2026-07-27 §3a; 2026-07-11 §3 and §5)
**Purpose:** Paste this file (or point to it) at the start of a new chat so work can continue without re-explaining context.

---

## 1. What this project is

A Streamlit-based tool that checks VHF maritime radio transcripts against SMCP (Standard Marine Communication Phrases) compliance rules, for Franklin's thesis. Two live codebases in the same repo:

- **`dashboard/app.py`** — the full-featured prototype (11 rules, most other pages still on mock data, no auth/DB enforcement yet in places).
- **`mvp/app.py`** — a small, deliberately scope-frozen MVP built to test one narrow hypothesis (see §3). 5 rules as of 2026-07-11 (was 3).

Both call into a shared engine: **`smcp_analysis/checker.py`** (the real detection logic — `dashboard/analysis/smcp_checker.py` is just a backward-compatible shim that imports from it).

Persistence: Supabase Postgres (EU region) with a local SQLite fallback, via `smcp_analysis/storage.py` / `dashboard/data/session_store.py`. Operator IDs are always one-way SHA-256 pseudonymized before storage — never store raw identity.

---

## 2. Governing documents (read these first in a new chat)

- `WP4.4 Activity guidelines FINAL.docx.md` — **the single main-reference document, confirmed by Franklin 2026-07-11.** Annex 7.1 "Updated Maritime Communication Risk Aspects" defines the canonical **36-risk-variable matrix** across 7 themes. `UPDATED-Maritime Communication Risk Impact Score.docx.md` is now superseded (marked as such in that file) — do not use it as a source going forward.
- `Variable_Coverage_Tracker.md` — **new (2026-07-11).** Maps all 36 canonical WP4.4 variables to their WP4.3 corpus source, `smcp_checker.py` rule (if any), F1, and MVP/dashboard wiring status. This is now the reference for "what's built vs. what's left" — supersedes the scattered variable-count mentions previously in the two docs below.
- `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` — the original full 5-phase build plan. Stale "37 variables" figures corrected to 36 this session.
- `SMCP_Dashboard_MVP_Scope.md` — freezes the MVP to 3 rules until the hypothesis is validated. Stale "39 variables" / "28 of 39 corpus variables" figures corrected this session (now 36 / 18 of 36, per `Variable_Coverage_Tracker.md`).
- `SMCP_Dashboard_TwoIncrement_Plan.md` — sequences the full build into Increment 1 (real engine + DB, → Article I) and Increment 2 (input router, real outputs, validation + hosting, → Article II). Has a **Backlog / Work Plan** table at the bottom (added 2026-07-10) tracking speaker parsing and emotion detection as separate line items.

### Research / publication documents (in `research/`) — added to this list 2026-08-18

These were previously not listed here, which made it easy to change the build plan without changing the documents that describe it. All were updated 2026-08-18 and are now mutually consistent; keep them that way.

- **`ThesisProposal_SMCP_Dashboard_Nyairo_2026_v6_GraphArchitecture.docx` — ⭐ THE LIVE PROPOSAL (new, 2026-08-18 second pass).** Full 12-section proposal built from scratch: background, problem, RQs and objectives, literature review including §4.4 computational graphs and §4.5 the validation-paradigm argument, methodology with the complete 9-node architecture, the two-article structure, governance, an explicit scope/delimitations section, risks, timeline, outputs, references. **This is what you send to the supervisor.** ~16 pages.
- `README_GRAPH.md` (project root) — the Graph Implementation Blueprint. Node inventory, hybrid detection map, Mermaid flowchart, full state schema, latency projection with honest caveats. Intended as a thesis appendix and the technical reference for Article I.
- `ConceptPaper_ArticleI_GraphArchitecture_Nyairo_2026.docx` — 3-page concept paper for Paper 1. Problem, proposal, RQ, validation strategy, what is deliberately not claimed, connection back to the proposal.
- `ConceptPaper_ArticleII_ExpertValidation_Nyairo_2026.docx` — 3-page concept paper for Paper 2. Same structure, centred on the escalation-as-control-flow claim and the expert protocol.
- `ThesisProposal_SMCP_Dashboard_Nyairo_2026_v5.docx` — **superseded by v6.** Retained for history. Note it still frames Article I as a precision/recall study, which the 2026-08-18 rescoping reverses — do not work from it.
- `ExtendedAbstract_SMCP_Dashboard_IMLA31_IMEC36_Nyairo_2026.docx` — extended abstract, IMLA31 / IMEC36, Le Havre, 27–30 Oct 2026.
- `FNyairo_2026_SMCP_Dashboard_IMLA31.docx` — the short structured abstract (Introduction / Aims / Methods / Results / Conclusion) on the conference template.
- `DigiMar_SMCP_Dashboard_MVP_ConceptNote_Nyairo_2026.docx` — internal DigiMar stakeholder concept note for the August 2026 presentation. Contains the MVP scope, technical stack table, and the timeline to the IMLA31 full-paper deadline (15 Aug 2026).
- `SMCP_Dashboard_Usability_and_Functionality.docx` (in the **root**, not `research/`) — the design-framework + functional catalogue + SUS protocol scaffold that feeds **Article II**. Easy to miss because of where it sits; it is the closest thing to an Article II outline that exists.
- `Designing an Interactive SMCP Compliance Dashboard ... v2.docx` — the **expanded/vision** proposal. **Revised in place 2026-08-18 (second pass)**: new §4.5 on computational graphs; §5.2 reframed as a parallel hybrid 36-node graph with the LLM layer demoted to a future Semantic Arbiter node; §5.3 gains the Conditional Risk Router; §5.4/5.5 gain the terminal-render and prerequisite-DAG logic; §6 gains the Checkpointer audit-trail argument and marks Federated Learning as future work; five references added. It is now coherent with v6 rather than contradicting it, but it remains the *vision* document — v6 is the thesis proposal. `research/GraphEngineering_Revisions_2026-08-18.md` holds the earlier reviewable text segments and is now largely superseded by the applied edits.

---

## 3. Current status — what's done

- **Engine extracted** into `smcp_analysis/checker.py` as a standalone, unit-testable package (Increment 1, step 1 — done).
- **11 rules implemented** in the main dashboard (`dashboard/app.py`), covering a subset of the full risk matrix. Rule tiers by measured F1 on the 2,238-turn annotated corpus:
  - **Core (wired into MVP):** V1.1 (0.995), V4.3 (0.972), V2.1 (0.791).
  - **Borderline (wired into MVP 2026-07-11 — see "second pass" below):** V4.2 (0.264), V3.1 (0.226).
  - **Parked/excluded:** V1.2 (0.005 — needs exchange-position context, real engineering not a regex fix), V2.5 (0.346), V2.7 (0.106), V5.2/V5.3 (≈0).
- **Text-label speaker parsing** (`split_speaker_label()`, moved 2026-07-11 to `smcp_analysis/text_parsing.py` — was a private `dashboard/app.py` function; now shared with `mvp/app.py` too, see "second pass" below) — reads an explicit "VESSEL:" / "STATION VTS -" style label already typed at the start of a transcript line and splits it into `speaker` + `utterance`. Applied to DOCX upload (previously discarded speaker entirely) and as a fallback for empty-speaker CSV/XLSX rows. **This is plain text parsing, not audio recognition** — committed and pushed (commit `3997877`).
- **Real audio speaker recognition (diarization)** and **emotion detection** were reviewed against a shared pipeline architecture diagram (Modules 1–5) and explicitly scoped: diarization → Increment 2, Input router step 3 (needs real audio/ASR first); emotion detection → deferred as a separate future research direction, not part of this thesis. Documented in the Backlog table in `SMCP_Dashboard_TwoIncrement_Plan.md`.
- **Visualization audit completed** on both codebases:
  - Main dashboard "This Session" tab: KPI card row, Session Timeline (`go.Scatter`), Compliance Heatmap (`go.Heatmap`), Violation Detail Table. (Top Compliance Gaps HTML list — flagged as the one redundant widget — **removed 2026-07-11**, see "second pass" below.)
  - Main dashboard "Trend" tab: operator summary card, Compliance Trend line, Theme Radar / IALA Domain Bar (toggle, mutually exclusive).
  - Prior decluttering already removed: a severity donut, a standalone domain bar chart, an Operator Scorecard ring, a Violation Frequency bar chart (confirmed via existing code comments).
  - **MVP has zero chart-based visuals** — entirely HTML/CSS (conic-gradient gauge + colored risk bars). Completely different, non-overlapping situation from the main dashboard.
- **Variable-count discrepancy resolved this session:** confirmed **36** is the canonical total across both reference documents (`UPDATED-Maritime Communication Risk Impact Score.docx.md` and `WP4.4 Activity guidelines FINAL.docx.md` — Annex 7.1 "Updated Maritime Communication Risk Aspects"). Both documents independently show the same anomaly: Theme 1 "Message Structure" header claims 5 items but only 4 are listed (an unresolved gap in the underlying framework, not a copy error). Theme 5 has a labeling inconsistency across the two docs (one repeats "Understood" twice, the other uses "Recieved" as the 8th item with an identical description) but the count of 8 is consistent either way.
- **Git status (as of the first pass, before "second pass" below):** all reviewed work is committed and pushed. Sandbox has no stored GitHub credentials, so pushes must be run by Franklin on his own machine using his GitHub PAT — this has worked twice this project (commits `62ac33e`, `3997877`), confirmed in sync via `git fetch` + `git log`. **As of the second pass this same day, the code changes (`mvp/app.py`, `dashboard/app.py`, new `smcp_analysis/text_parsing.py`, new `dashboard/eval_harness_holdout.py`) are NOT committed** — the bash-mount staleness bug in §6 made `git add` on the two edited-in-place files unsafe to run in-sandbox this session (it was tested once and silently staged stale pre-edit content — caught and reset before anything was committed). The doc changes (`HANDOVER.md`, `Variable_Coverage_Tracker.md`, `SMCP_Dashboard_MVP_Scope.md`, `SMCP_Dashboard_TwoIncrement_Plan.md`) are new/edited files too and weren't committed either, to keep one clean commit boundary. **Franklin needs to run `git add` + `git commit` (+ `git push`) himself, from his own machine, for all of this session's changes** — same "commit locally, push locally" pattern as before, just extended to the commit step too this time because of the staleness bug.
- **Streamlit Cloud AttributeError** (session_store.backend()) — diagnosed as environmental/stale deployment, not a code bug (code was verified correct by direct import testing in sandbox). Fix communicated: reboot via Streamlit Cloud "Manage app," check full logs if it recurs.

### 2026-07-11, second pass — items 2, 3, 4, 5 from §5 below

All four picked up and actioned in one session (this file's own §5 numbering, items 2–5). Full detail in `Variable_Coverage_Tracker.md`'s "2026-07-11 session" section and the Two-Increment Plan's Backlog table (items B1a, B4, B5, B6) — short version:

- **MVP rule expansion — done.** `mvp/app.py`'s `MVP_RULE_IDS` now includes V4.2 and V3.1 alongside the original 3 (V1.1, V2.1, V4.3). No new engineering — both were already implemented and evaluated, just un-hidden from the MVP's filter. MVP is 5 rules / 8 of 36 canonical variables, not 3 rules / 4.
- **MVP "borrow from main" enhancements — done.** Added to `mvp/app.py`: a third "📄 Upload CSV" tab (same speaker/timestamp/utterance column convention as the dashboard's Upload Session page), a Violation Detail Table, and a Session Timeline chart (`plotly` — this is the MVP's first chart-based visual; everything else on that page is HTML/CSS). Also refactored: `split_speaker_label()` moved out of `dashboard/app.py` into a new shared module, `smcp_analysis/text_parsing.py`, so both apps import the same parser instead of maintaining two copies of the regex. `mvp/app.py`'s own "how to run" pip line now includes `pandas`/`plotly`.
- **"Top Compliance Gaps" removed — done.** Dropped from the main dashboard's This Session tab (it duplicated the Violation Detail Table at row level and the Compliance Heatmap at aggregate level). The heatmap now runs full width where the two-column split used to be.
- **Held-out eval harness — built and smoke-tested, not yet run on the real corpus.** New file `dashboard/eval_harness_holdout.py`: reproducible seeded 80/20 train/holdout split (matches "~20%" in `SMCP_Dashboard_MVP_Scope.md`'s own "Immediate next 3 steps"), scores each slice separately, writes a CSV. **Important finding this session: the full 2,238-turn annotated corpus (`maritime_vhf_corpus_full.xlsx`) that every F1 number in this project traces back to is NOT present in this Cowork project folder** — only the smaller `maritime_vhf_corpus.xlsx` (397 turns, 2 of the 8 scenario sheets) is. The harness was run successfully against that 397-turn file as a mechanism smoke test (output saved as `eval_results_holdout_SMOKETEST_397turns.csv`, deliberately named so it can't be mistaken for the real numbers) — it is NOT the Article I deliverable. **Franklin: to get the real holdout table, run `python eval_harness_holdout.py /path/to/maritime_vhf_corpus_full.xlsx` from `dashboard/`, wherever that file lives on your machine — or drop a copy into the project folder so the default lookup finds it.** The script's own docstring has two more caveats worth reading before citing its numbers anywhere (which corpus file it used is always printed at the top of its output; and this still isn't a true ML-sense blind test since the rules were tuned by inspecting this same corpus).
- **Rule coverage expansion, V1.2 fix, SentenceTransformer semantic layer (Two-Increment Plan Increment 1, engine items 2–4) — deliberately not attempted.** Each is a substantial, multi-session engineering/research undertaking (V1.2 needs exchange-position context threaded through the whole ingest path; the semantic layer is a new architecture, dependency, and evaluation methodology). Rushing any of them risked introducing unverified regressions into the evaluated engine. Flagged as the next real engineering work, needs prioritizing with Franklin.

---

## 3a. 2026-07-27 session — rule-noise fix (V2.7, V4.2)

**Full detail with method, numbers and caveats: `Variable_Coverage_Tracker.md`,
section "2026-07-27 session".** Short version:

- **Git status correction.** §3's warning that the 2026-07-11 second-pass
  changes were left uncommitted is **out of date** — they were committed in
  `0bd2eff` + `deb30af` (an accidental two-commit split of one logical change;
  `mvp/app.py` landed in both). The bash-mount staleness bug described in §6
  **did not reproduce this session**: byte counts moved correctly after every
  Edit and bash's view stayed consistent with the Read tool throughout. §6 is
  left in place as a caution, but verify before assuming it applies.

- **Two rules were not merely noisy — they were wrong.**
  - **V2.7 had inverted polarity.** It flagged the *absence* of an intention
    marker. Its mapped corpus variable, `modal_verbs`, is coded Expected=0 on
    every annotated turn — a violation is a modal verb being *present*. It
    also checked the wrong lexicon. Rewritten as a modal-verb-present check:
    **F1 0.133 → 0.983**, and 154 false positives (the engine's largest single
    FP source) dropped to 2.
  - **V4.2 was blind to 98.7% of its own gold signal.** `forms_of_politeness`
    supplies 150 of its 152 violations, and the rule explicitly excluded
    politeness forms as "not operationally harmful" — an editorial judgement
    the corpus does not share. Politeness lexicon added: **F1 0.206 → 0.930**,
    recall 0.120 → 0.933.
  - **Engine-wide MICRO F1 0.615 → 0.825** on the 397-turn corpus. Held-out
    check (seed 42, 80/20): train 0.827 vs holdout 0.816, delta −0.01 — the
    gain generalises within this corpus.

- **The diagnostic that found both is reusable and worth keeping.** Scoring
  alone couldn't explain the noise; reading the gold **Expected** column per
  corpus variable and classifying each as REQUIRED vs DISCOURAGED could. A
  rule has one polarity — if it disagrees with its mapped variable, no regex
  tuning can fix it. Re-run this whenever a rule is added or remapped.

- **New: the project's first tests.** `smcp_analysis/test_checker_rules.py`,
  9 regression tests locking in the polarity and lexicon of both fixed rules.
  Runs under pytest or standalone. Both defects fixed this session were
  invisible to a running app — they only surfaced by scoring against gold,
  which is precisely the argument for having tests here.

- **Do not overclaim V2.7's 0.983.** "Use of modal verbs" is a definitionally
  lexical variable — an annotator coding it is effectively running a word
  list, so a regex reproducing that list scores near-perfectly by
  construction. The defensible claim is *"this variable is fully
  rule-detectable,"* not *"the engine detects it well."* Same for the general
  caveat that none of this is a blind test.

- **Left deliberately untouched:** V5.3 (`spelling_digits` has **zero**
  annotated turns in the 397-turn subset — no local signal to verify any
  change against; fix it in the same pass that gets the full corpus) and the
  MVP's `F1_PCT` table (still shows V4.2 at 26.4 — a full-corpus figure that
  predates the fix; overwriting it with a subset figure would be worse than
  leaving it visibly stale, and it is flagged in-code).

- **Files changed:** `smcp_analysis/checker.py` (both rules + docstring
  inventory), `smcp_analysis/test_checker_rules.py` (new),
  `dashboard/corpus_mapping.py` (notes resolved), `dashboard/app.py`
  (remediation copy + Learning Module gap note for V2.7's new scope),
  `mvp/app.py` (stale-figure warning only), `Variable_Coverage_Tracker.md`,
  `HANDOVER.md`, `SMCP_Dashboard_TwoIncrement_Plan.md`. New eval output:
  `dashboard/eval_results_holdout_397turns_AFTER_rulefix.csv`.
  **Not committed** — review and commit locally (see §6 on `git push`).

---

## 3b. 2026-08-18 session — graph engineering adopted as the architectural pattern

**No code was written this session.** The change is architectural and documentary: graph engineering (stateful, node-based orchestration — LangGraph) was formally adopted as the core pattern for the detection engine, and every document that describes the system was updated to match. The engine itself is unchanged and still linear — that work is now §5 item 5.

**The argument, in short.** The 36 WP4.4 risk variables have no precedence relation among them; the linear evaluator imposes an ordering the construct does not contain. Restructuring them as parallel worker nodes over a shared typed state buys three things the thesis actually needs: latency bounded by the slowest variable rather than the sum of all 36 (VTS intervention horizons are measured in seconds), per-variable P/R/F1 obtainable by exercising one node in isolation (this is Article I's deliverable table), and checkpointed provenance for reproducibility and GDPR explainability. Separately, risk-tier assignment becomes a **conditional routing edge** rather than a label read after scoring, so a Critical detection bypasses composite aggregation instead of being diluted inside a weighted mean.

**Documents updated (all in this folder):**

| Document | What changed |
|---|---|
| `research/ThesisProposal_..._v5.docx` | New §5 subsection "Shared System Architecture: Graph-Based Orchestration" (3 paras); Article I para gains node-isolation/latency/determinism reporting; Article II para gains the conditional-router argument; objectives 1–2 amended; expected outputs amended; October 2026 timeline row re-sequenced (schema → nodes). **All "37 variables" corrected to 36.** |
| `research/ExtendedAbstract_..._IMLA31_IMEC36_....docx` | New shared-architecture paragraph in Methodology; objectives 1–2 amended; outputs amended; 37 → 36. |
| `research/FNyairo_2026_SMCP_Dashboard_IMLA31.docx` | Methods section: graph node execution + conditional routing edge; 37-variable → 36-variable. |
| `research/DigiMar_..._MVP_ConceptNote_....docx` | §2.1 gains an architecture paragraph (why graph-first is an MVP decision, not a later optimisation); §2.2 gains the routing edge; new "Orchestration" row in the technical stack table; June and Sept–Oct timeline rows re-worded; 37 → 36 (and "remaining 11 variables" → 10, since 36 − 26 = 10). |
| `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` | New Phase 2 sub-task **2a** (refactor to parallel graph nodes, with contract, scaffolding, and definition of done); new Phase 4 sub-task **12a** (risk tier as conditional edge); §0 gains a second structural-gap bullet; Function Map rows 6 and 11 updated; "Immediate next 3 things" re-ordered to put the refactor first; Phase 2 estimate 10–15 d → 13–19 d, Phase 4 6–9 d → 7–11 d. |
| `SMCP_Dashboard_TwoIncrement_Plan.md` | New engine item **1b** in Increment 1 (gates items 2–4); item 2, 4, 5 re-worded; new item **3b** in Increment 2 (routing edge before real outputs); new backlog row **B9**; B6 marked blocked by B9; Increment 1 ≈3 weeks → ≈3.5 weeks. |
| `SMCP_Dashboard_Functions.html` (root, `research/`, `OUTPUTS/` — all three copies kept identical) | Two new functions: **F2.8 Parallel Graph Node Execution** and **F3.7 Critical Risk Conditional Router**. F2.1, F3.1, F3.3, F3.5 descriptions updated. **Also fixed a pre-existing count bug:** the static header said "40 Functions" while the JS array actually held 44 (now 46). The displayed figure was always correct at runtime because the script overwrites it from `filteredFns.length` on render — but anyone reading the file source, or screenshotting before JS ran, saw 40. Static value now matches the data. Note this still differs from the Action Plan's Part A table, which lists 42 rows — the HTML has four functions the table does not. Worth reconciling once, but not urgent. |
| `SMCP_Dashboard_Usability_and_Functionality.docx` | Not on the original update list but picked up in the sweep — it is **Article II's supporting material**, and the router is Article II's central design claim. §5 gains a paragraph explaining that prioritisation is enforced architecturally (routing edge) rather than visually, and reframing the expert protocol's sharpest question as *"does the system escalate the cases the expert would escalate?"*; §7 gains an honest limitation noting the architecture is committed but not yet built, and that build state should be recorded per validation session. 37 → 36 throughout, including two table cells. |
| `research/GraphEngineering_Revisions_2026-08-18.md` | Drafted insert/replace segments for the **v2 expanded proposal** (`Designing an Interactive SMCP Compliance Dashboard ... v2.docx`). **Not applied** — that document is the future-work vision, not the thesis critical path, so the segments were left as reviewable text. |

**One inconsistency was resolved as a side effect.** The research documents all said **37 variables**; the code, tracker, and build plans said **36** (canonical, per `WP4.4 Activity guidelines FINAL.docx.md` Annex 7.1 — settled 2026-07-11, see §5 item 1). The research documents had been missed in that pass. They now all say 36. If a "37" resurfaces anywhere, it is a stale figure, not a competing count — with one exception: `smcp_data/variables.py`'s disconnected 37-item MAYDAY/distress taxonomy is a known, separately-tracked piece of debt, not a variable-count error.

**Two claims the code now owes evidence for.** The proposal and both abstracts now assert (a) that parallel execution bounds latency by the slowest variable, and (b) that per-variable accuracy is measured node-by-node. Neither is currently true of the engine. The refactor's definition of done includes logging per-node timing and a determinism check precisely so these become measured figures rather than architectural assertions. Do not submit either abstract's methods section as final until that run exists.

---

## 3c. 2026-08-18 session, second pass — full graph specification + validation rescoping

Still no code. Two things happened, one architectural and one methodological, and the second is the bigger deal.

**1. The architecture was specified in full.** The nine-node graph is now written down completely rather than gestured at: Input Router → Signal Quality Gate → 36 parallel variable nodes (Hybrid Map: regex for lexical/structural, SentenceTransformers for semantic/contextual, method assigned in configuration) → Consensus & Categorization → IALA V-103 Risk Stratification → **Conditional Risk Router (circuit breaker)** → Remediation Linker (prerequisite DAG) → Persistent Updater (Checkpointer) → Dashboard Renderer. Orchestration is `asyncio.gather`. The state schema is fixed (Pydantic `SessionState`, see Action Plan §1.6 and `README_GRAPH.md` §5).

**2. Article I was rescoped from statistical accuracy to architectural feasibility.** This is the consequential change and it is documented at length in §7 below. In short: no more precision/recall/F1 as the thesis claim; Article I claims coverage + latency + structured output + determinism; operational validity moves to expert review in Article II. **Read §7 before doing anything that touches Article I.**

**New documents created:**

| File | What it is |
|---|---|
| `research/ThesisProposal_..._v6_GraphArchitecture.docx` | The full 12-section proposal. Supersedes v5. ~16 pages. |
| `README_GRAPH.md` (root) | Graph Implementation Blueprint — nodes, Mermaid flowchart, state schema, latency projection. Thesis appendix material. |
| `research/ConceptPaper_ArticleI_....docx` | 3-page concept paper, Paper 1 |
| `research/ConceptPaper_ArticleII_....docx` | 3-page concept paper, Paper 2 |

**Documents revised:**

| File | Change |
|---|---|
| `research/Designing ... v2.docx` | New §4.5; §5.2 reframed (36 parallel nodes + Hybrid Map + LLM to future work); §5.3 Conditional Risk Router; §5.4/5.5 terminal render + prerequisite DAG; §6 Checkpointer + FL as future work; 5 references added |
| `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` | New §1.6 Graph State Schema (with the Pydantic sketch); Phase 2 items 5–7 rewritten around nodes / config-driven Hybrid Map / `asyncio.gather` fan-out; **F1 requirement removed and replaced with an operational validation posture**; Phase 4 item 13 rewritten as prerequisite-DAG traversal; Function Map row 9 rescoped; open-items note rewritten |
| `HANDOVER.md` | This entry; §5 item 0; §6 asyncio/decoupling note; §7 rewritten for the rescoping |

**Latency claim — one correction worth carrying forward.** The clean `36X → 1X` figure holds only for a homogeneous regex workload. On the realistic hybrid mix, with semantic nodes sharing one batched encoder pass, the projection is closer to **3×**, because the batch becomes the slowest single node. `README_GRAPH.md` §6 works this through. Report the measured figure, not the idealised one — and do not use the phrase "real-time" without stating a deadline against which it is measured.

---

## 3d. 2026-08-18 session, third pass — MVP conference deck

**New folder: `presentation/`.** A 15-slide deck for a mixed DigiMar-and-academic audience, 10–12 minutes.

> **⭐ Use `SMCP_MVP_Conference_Deck_Novia.pptx` — that is the live deck.** It is built on Novia's **2026 brand template** (`Novia-Presentation-template-EN.pptx`, also in this folder): white slides, black headings, `#FF1324` red, Be Vietnam Pro, brand cover and closing slides with the real photography, and the template's own footer strip. The earlier `SMCP_MVP_Conference_Deck.pptx` / `.pdf` are the **pre-template dark-navy draft** — superseded, kept only because the sandbox cannot delete files from this folder. Delete them yourself when convenient.

- `presentation/SMCP_MVP_Conference_Deck_Novia.pptx` — the deck. **Every slide has speaker notes** carrying the timing guidance and the answers to the questions each slide invites.
- `presentation/SMCP_MVP_Conference_Deck_Novia.pdf` — render, for a machine that isn't yours.
- `presentation/assets/N09–N11_*.png` — the three architecture/argument diagrams in **Novia brand colours** (these are the current ones). `09–11_*.png` are their superseded dark-theme originals.
- `presentation/assets/01–08_*.png` — the dashboard screens. Unchanged: they depict a dark-themed app, so they stay dark on the white slides.

**The deck is now script-built — do not hand-edit and expect it to survive.** `presentation/build/` holds four files, so the whole thing regenerates in seconds after any content change:

```bash
cd presentation/build
python3 build_deck.py                                  # ../SMCP_MVP_Conference_Deck_Novia.pptx
python3 add_animation.py ../SMCP_MVP_Conference_Deck_Novia.pptx   # transitions + builds, in place
python3 make_notes_docx.py                             # ../SMCP_MVP_Speaker_Notes.docx
```

| File | What it owns |
|---|---|
| `build_deck.py` | Content and layout |
| `speaker_notes.py` | The presenter script — one entry per slide, imported by both the deck build and the printable notes |
| `add_animation.py` | The OOXML python-pptx cannot write: `<p:transition>` per slide and the `<p:timing>` build tree |
| `make_notes_docx.py` | Renders the script to a printable Word document |

If you edit the deck in PowerPoint and later re-run the scripts, your manual edits are lost. Edit the script instead.

**Speaker notes are two-tier (settled 2026-08-22).** `speaker_notes.py` holds both, and they serve different moments:

| | `DECK_NOTES` → PowerPoint notes pane | `NOTES` → printable script |
|---|---|---|
| Style | Prompts. Bullets of substance, no prose to read aloud | Full script with the lines to say |
| Contains | Timing, build order, the points to make, the hard numbers, the question the slide invites | Everything above plus `OPEN` / `LAND` phrasing and full citations |
| Size | ~14,800 chars | ~23,700 chars, 12 printed pages |
| Use it for | Presenting — glanceable in peripheral vision | Rehearsing, and as the reference copy |

The first draft put the full script in the notes pane. That is the wrong artefact for delivery: a presenter reading sentences off a monitor stops talking to the room. The deck notes are now prompts — *"the asymmetry is the whole point"*, *"⚠ do not use the 80% figure"*, *"Expect: just weight the critical variables more heavily? → re-weighting shifts where dilution happens, doesn't remove it"* — while the script keeps the full wording for rehearsal.

Two things keep both honest automatically. `add_animation.py` rewrites the "N clicks" figure in each slide's notes from the real build-step count, and `make_notes_docx.py` reads slide titles and step counts back out of the built deck. Neither the notes pane nor the printed script can drift from what is on screen. Anticipated-question answers are drafted for the three that will actually come: *how do you know detection is correct*, *why not just use an LLM*, and *could this run live in a VTS centre* — all on slide 16's notes.

**Animation design (revised 2026-08-22).** Transitions vary by slide role: fade on the cover, architecture, consortium and closing; push-left through the argument slides; wipe on the dilution reveal; cover-left across the five demo slides; horizontal split on the two-column verdict.

Builds are **step-by-step, one click each, and grouped by narrative unit rather than by position**. The heading arrives first, then each content unit in turn, with the key-point strip last. **85 build steps across the deck**, 3–8 clicks per slide. Cover, consortium and closing self-assemble rather than waiting for clicks. The template footer strip never animates.

*A unit is a whole idea, not a line.* The grouping in `add_animation.py` is containment-aware: a card animates together with every shape sitting inside it, and loose shapes sharing a row (a bullet dot with its heading and body) animate together too. An earlier version grouped purely by vertical band, which split a stat card from its own caption across two clicks — the point arrived in two halves and the narrative was hard to carry. If you ever change `card()` in `build_deck.py` to a shape other than a rounded rectangle, update the `prst == "roundRect"` test that detects containers, or the grouping silently reverts to line-by-line.

**Key-point strips (new).** Every content slide carries a one-line takeaway at the bottom — a red ▸ marker, the point in bold, and any source or caveat beneath it in small grey italic. Each is distilled from that slide's speaker notes and animates in **last**, so the presenter builds the content and then lands the point. The full notes remain in the notes pane; the strip is the compressed version.

**Exit animations are still deliberately omitted** — removing content mid-slide costs comprehension more than it adds, and none of these slides argue by swapping one thing for another. Slide 7 is the only real candidate if you ever want one.

**Two template gotchas worth remembering.** On the cover and closing slides the white card *is* the title placeholder — resizing that placeholder shrinks the card, so change only its contents, margins and anchoring. And three consortium logos in `DigiMar PPTv2.pptx` (Rijeka, Slovenian Ministry, Swedish Maritime) ship with a checkerboard or grey plate **baked into the pixels**, not as alpha; the extraction step in this session whitens low-saturation light pixels to clear them.

**Brand mapping worth reusing elsewhere.** The 2026 palette maps cleanly onto the risk tiers, so the diagrams are on-brand without inventing colours: Critical `#FF1324` (brand red), High `#FF7C36` (brand orange), Advisory `#FFB838` (brand amber), OK `#5DD089` (brand green), lexical nodes `#5993EE` (brand blue), semantic nodes `#B082FF` (brand purple). Use the same mapping in the articles and the thesis figures.

**Structure:** title → background → where DigiMar stops → the 36-variable taxonomy → RQs and the two articles → the compliance graph → why a graph not a list → five demo slides (access · ingest · results · evidence · output) → what the MVP does and does not establish → way forward and asks.

**The dashboard screenshots are faithful recreations, not captures.** Streamlit cannot run in the Cowork sandbox, so each screen was rebuilt from the real theme CSS, gauge geometry, and risk-bar code in `mvp/app.py` — same palette (`#0a1628` / `#00b4d8` / the three tier colours), same layout, same copy. **The numbers in them are real**: the demo transcript was run through `smcp_analysis.checker` and MVP-filtered, producing 14.3% compliance and 11 deviations (6 × V1.1, 3 × V2.1, 2 × V4.3) across 7 utterances. If you want true captures before the talk, run `streamlit run mvp/app.py`, grab the eight screens, and swap them into `presentation/assets/` under the same filenames — the deck picks them up on rebuild.

**One thing the deck says out loud that is worth keeping.** V1.1 fires on six of seven utterances because the engine is per-turn and wants identification on every turn. This is over-flagging, it is visible on the results slide, and the deck names it as the motivation for exchange-level analysis (§5 item 9) rather than hiding it. That is the honest framing and it also happens to be the best answer to the obvious audience question.

> **⚠ Variable-ID mismatch to resolve before any submission.** The graph-engineering brief (and therefore the v6 and v2 proposal text) gives the semantic-variable examples as *"V4.3 ambiguity, V3.1 navigational intent"*. In the implemented engine, **V4.3 is Contractions and V3.1 is Transmission Length** (`smcp_analysis/checker.py`; confirmed against `Variable_Coverage_Tracker.md`). Ambiguity belongs to Theme 5 and communication style to Theme 7. The architecture diagram in `presentation/assets/09_architecture.png` sidesteps this by labelling the semantic examples by theme rather than by ID — but **the proposal text still carries the wrong IDs**. Either correct the IDs in v6 §5.2 and v2 §5.2, or reassign the variables deliberately and update the code. Do not leave the two disagreeing.

---

## 3e. 2026-08-23 session — deck notes finalised; deck is now stable

Short session, presentation-only, no code touched. Closes out the two-tier speaker-notes work flagged as "settled 2026-08-22" in §3d — that description was already correct; this pass is where it actually shipped into the live files.

**What changed:**
- `speaker_notes.py` gained the `DECK_NOTES` dict (16 entries, ~14,800 chars) and its module docstring now explains the two-tier split. `NOTES` (the full script, ~23,700 chars) is unchanged — Franklin's instruction was explicitly "printable script can remain."
- `build_deck.py` now imports `DECK_NOTES` (not `NOTES`) for `sl.notes_slide.notes_text_frame.text`. Rebuilt end-to-end (`build_deck.py` → `add_animation.py` → `validate.py`) — **all validations passed**, 16 slides, 16 transitions, 16 timelines, click-count sync clean.

**File status as of this session — check before editing further:**

| File | Status |
|---|---|
| `presentation/SMCP_MVP_Conference_Deck_Novia.pptx` | **Live, current.** Notes pane now prompt-style. This is the file to open. |
| `presentation/SMCP_MVP_Speaker_Notes.pdf` | Refreshed, current. |
| `presentation/SMCP_MVP_Speaker_Notes.docx` | **Stale — could not be overwritten, file was open in Word.** Content is still correct (its source, `NOTES`, was not edited this session) but the in-body click-count sync may be one revision behind. Re-run `python3 make_notes_docx.py` once Word is closed, or just trust the `.pdf`. |

**Cleanup still pending, sandbox-protected (cannot delete from Cowork side):** `presentation/SMCP_MVP_Conference_Deck.pptx` / `.pdf` (pre-template dark-navy draft), `presentation/SMCP_MVP_Conference_Deck_Novia_preview.pdf` (stale render), `presentation/SMCP_MVP_Conference_Deck_Novia_v2.pptx` (intermediate build, now superseded by the main file). None of these are referenced by the build scripts — safe for Franklin to delete locally whenever convenient. Also a stray `~$SMCP_MVP_Speaker_Notes.docx` Word lock file will clear itself once Word closes.

**Deck is now considered feature-complete for the conference.** No open items against it unless Franklin flags something after a rehearsal read-through.

---

## 3f. 2026-08-23 session, second pass — TXT upload, naming fix, and chatter.ai removal

Three separate pieces of work. The first two are small and shipped; the third is a scope decision with document-wide consequences and is **only partly applied** — see the blocker at the end.

### Code (shipped, committed, deployed)

- **Plain-text transcript upload added** to `dashboard/app.py`'s Upload Session page. `.txt` accepted by the uploader, new orange TXT pill in the format legend, and a new parse branch: one line = one utterance, speaker labels read via the shared `split_speaker_label()` parser, everything landing in a single "General" theme (plain text has no headings to split on). Same row shape as the CSV/DOCX paths, so it flows into `analyse_utterances()` unchanged.
- **Naming inconsistency fixed.** The sidebar said "Compliance System" while the main pane said "Compliance Dashboard". Both now read **Dashboard** (Franklin's preference), including the Home page welcome banner.
- **`python-docx` was missing from `dashboard/requirements.txt`** — this was a live bug, not a cosmetic one. DOCX uploads on Streamlit Cloud failed with `No module named 'docx'`, which the page caught as a parse error and returned early, so **Step 2 and the Analyse Session button never rendered**. It presented as "the Analyse button is missing." Dependency added.
- **Five commits landed** (`b13cfe8`, `6869ee8`, `1b129ab`, `567c9eb`, `95c77c4`) clearing ~6 weeks of uncommitted work — the 2026-07-27 rule fixes, the 2026-08-18 graph docs, and the presentation build scripts, none of which had been committed. A **stale `.git/index.lock` from 2026-07-27** was blocking all commits and had to be removed first (see §6).
- **Deliberately left untracked:** `SMCP_Corpus_Exchanges.md`, `dashboard/extract_corpus_transcripts.py`, `exchanges/`, `maritime_vhf_corpus 1.xlsx`. That workbook is **not** the 2,238-turn annotated corpus — it has sheets `GENERAL` / `Entering VTS area` / `Traffic info` at 83–126 columns and no gold `Expected` columns. It appears to be corpus-extraction work from a session not logged here. **Identify it before committing it.**

### Scope decision: audio and ASR are out of thesis scope

**Franklin's call, 2026-08-23.** All references to the named ASR service (`chatter.ai`) are removed from the project documents, and the input layer is now defined as *pre-existing speaker-labelled transcripts (CSV / Excel / Word / plain text) plus direct typed entry*. Audio is deferred to future work as a **generic transcription layer** — an interface, not a dependency.

The methodological argument for it, worth keeping: decoupling detection from ASR means speech-recognition word-error rate stops being an uncontrolled variable sitting underneath every downstream measurement. It also removes a proprietary external dependency from the critical path. This composes cleanly with the 2026-08-18 validation rescoping (§7) — Article I already claims coverage, latency and determinism rather than accuracy, and it is easier to defend both claims when the input is a fixed artefact rather than a model output.

**Applied and verified clean (zero residual references):**

| File | Change |
|---|---|
| `ExtendedAbstract_..._IMLA31_IMEC36_....docx` | Background para rewritten; **RQ1 rewritten** — it still carried the pre-rescoping *"How accurately does the layer detect and classify…"* framing, now feasibility-framed; outputs para and keyword list cleaned |
| `FNyairo_2026_SMCP_Dashboard_IMLA31.docx` | Methods: ASR-pipeline input → speaker-labelled transcripts |
| `DigiMar_..._MVP_ConceptNote_....docx` | 3 paragraphs + 2 table cells genericised |
| `SMCP_Dashboard_Usability_and_Functionality.docx` | 1 bullet + 2 table cells; transcript list updated to CSV/Excel/Word/Text |
| `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` | Input model line, §0 gap bullet, Function Map rows 1–2, **Phase 3 fully rewritten** (three input modes → two, with the delimitation argued and audio moved to a blockquoted future extension), Phase 5 and Part C hosting bullets |
| `SMCP_Dashboard_TwoIncrement_Plan.md` | Input router section rewritten (three doors → two); backlog row **B2 re-classified** from "planned Increment 2" to "deferred, out of thesis scope" |
| `README_GRAPH.md` | Mermaid flowchart: audio + transcription layer redrawn as dashed future-work nodes with a new `classDef future`; **Node 1** reads transcripts not mic/audio; **Node 2 renamed Signal Quality Gate → Transcript Quality Gate** and rescoped from ASR confidence to transcript well-formedness; `diarized_utterances` → `labelled_utterances` throughout the state schema |
| `SMCP_Dashboard_Functions.html` ×3, `SMCP_Learning_Module.html` ×3 | F1.1/F1.2 descriptions rewritten; page title, header sub-line and footer de-branded |
| `presentation/build/build_deck.py`, `speaker_notes.py` | 9 replacements across slide 3, slide 9 and the "not yet" panel. **The deck itself is NOT rebuilt** — the `.pptx` was open in PowerPoint. Re-run the three build commands in §3d once it is closed. |

**NOT applied — four documents were open in Word and could not be written:**

`ThesisProposal_..._v6_GraphArchitecture.docx` (7 refs), `ThesisProposal_..._v5.docx` (11), `ConceptPaper_ArticleI_....docx` (1), `SMCP_Dashboard_Progress_Report.docx` (1).

A ready-to-run, **idempotent** script is parked at **`research/apply_chatterai_removal_locked_docx.py`**. Close Word, then run `python research/apply_chatterai_removal_locked_docx.py` from the project root. It refuses to run while any lock file is present, so it cannot half-apply. Its docstring lists exactly what it changes.

**What it does to v6 is structural, not cosmetic** — worth reading before running:
- **§1.3 "Existing infrastructure: the DigiMar chatter.ai pipeline" is deleted entirely** (heading + both body paragraphs) and §1.4 renumbered to §1.3.
- **Objective O1** rewritten to ingest speaker-labelled transcripts.
- **§4.2** (ASR in maritime environments) is **retained but inverted**: the ASR-difficulty literature now *justifies the transcript delimitation* rather than introducing chatter.ai as the input layer. This is deliberate — deleting §4.2 would remove the strongest available argument for why decoupling from ASR is methodologically sound.
- **§5.1** rewritten around transcripts, and **carries the data-provenance justification that §1.3 used to hold** (Novia UAS + Estonian Maritime Academy material under the DigiMar data-access agreement). This matters: full removal of §1.3 otherwise leaves a hole where the corpus-access rationale was.

### Scope reversal, later the same day: Whisper is the ASR engine and audio is back in scope

**Franklin's call, 2026-08-23, superseding the transcript-only delimitation recorded immediately above.** Read both together — the earlier decision was in force for a few hours only, and any document still carrying "audio is out of scope" language is stale.

**The engine is OpenAI Whisper, self-hosted.** This is less of a change than it looks: chatter.ai was itself a pipeline *built on Whisper* — Whisper was always the transcription stage, wrapped in diarisation and SMCP matching. Naming Whisper directly strips the proprietary wrapper and names the open-source component underneath. Several documents already mentioned Whisper for exactly this reason.

**The justification, in the order that carries weight:**

1. **Open weights, MIT licence.** No per-minute API cost scaling with corpus size, no rate limit in the batch path, and — the point that actually matters for a thesis — no dependency on a commercial service that could be withdrawn, so a reviewer can re-run the pipeline after submission.
2. **Robustness under the conditions VHF presents.** Trained on a large heterogeneous multilingual corpus, so it degrades gracefully rather than failing sharply on low SNR, accent variation, code-switching, and dense proper-noun vocabulary. It is *not* accurate enough on this domain untouched — the honest claim is that it is a strong base for domain adaptation, not that it solves maritime ASR.
3. **Self-hostable, therefore GDPR-defensible.** Inference runs on your own EU infrastructure; VHF audio — personal data, arguably voice biometrics — never leaves the EU. This converts §7's data-governance position from intent into an architectural fact, and would be forfeited by routing the same audio through a third-country API.

**⚠ The architectural decision that protects Article I.** Bringing audio back in reintroduces ASR word-error rate underneath everything downstream, which is exactly what the earlier delimitation was avoiding. The resolution written into every document this session: **Whisper sits upstream of and outside the compliance graph** — it is node 0, not node 1. The 36-node graph is evaluated against *fixed transcripts*, so Article I's coverage, latency and determinism figures are not confounded by transcription error; ASR accuracy is measured separately, as a property of the ASR layer. Two components, assessed on their own terms. **The test of the boundary: the graph must not be able to tell whether an utterance was typed, uploaded, or transcribed.** If that ever stops being true, the separation has leaked and the Article I claim weakens.

**Applied and verified:**

| File | Change |
|---|---|
| `presentation/` deck | **Rebuilt end-to-end** — `build_deck.py` → `add_animation.py` → `make_notes_docx.py`. 16 slides, all transitions and builds reapplied. Slide 3 now credits open-source Whisper; slide 9 shows the audio path as specified-not-wired; the "not yet" panel is honest about it. Speaker notes gain a **"Why Whisper?" answer as question 0** on slide 16, plus the component-separation caveat under question 1. Deck text verified: 0 chatter.ai, 6 Whisper, 0 "out of scope". |
| `README_GRAPH.md` | Mermaid: audio + Whisper redrawn as live nodes (new `classDef asr`, replacing the short-lived `future` class). **New Node 0** (Whisper ASR + diarisation) added ahead of the Input Router; Node 1 takes three input modes; Node 2 quality gate again reads ASR confidence *and* transcript well-formedness. **New §2.1 "Why Whisper for the ASR layer"** with the three-reason argument, and **§2.1.1** on why the ASR layer sits outside the graph. |
| `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` | Input model line, §0 gap bullet, Function Map row 1 (⛔ → 🟡, retitled "Audio File Upload & Whisper Transcription"), **Phase 3 rewritten again** — three doors, Whisper rationale, ~7–10 d, with a warning to run Whisper as a separate local service rather than blocking the Streamlit thread. Phase 5 gains: size the VPS for Whisper, not for Streamlit. |
| `SMCP_Dashboard_TwoIncrement_Plan.md` | Input router back to three doors with the Whisper rationale and the outside-the-graph blockquote; **B2 restored** to "planned — Increment 2, door 3". |
| `ExtendedAbstract`, `IMLA31`, `DigiMar note`, `Usability doc` | Whisper named with a short rationale; Extended Abstract keywords gain Whisper/ASR; `Radford et al. (2023)` cited. |
| `SMCP_Dashboard_Functions.html` ×3 | F1.1/F1.2 rewritten for the three-path model; all three copies byte-identical. |

**Still blocked — Word was open all session.** v6 (7 chatter.ai refs), v5 (11), ConceptPaper I (1), Progress Report (1). Ready-to-run, idempotent, lock-guarded script parked at **`research/apply_whisper_asr_locked_docx.py`**. Close Word, then run it from the project root. It supersedes the earlier `apply_chatterai_removal_locked_docx.py`, which has been **deleted** so only one path exists.

Its v6 changes are substantive, not cosmetic: **§1.3 is retitled and both body paragraphs rewritten** around Whisper (retained, not deleted — it carries the provenance and prior-work framing); **§4.2 gains the full technology-selection argument**, which is where an examiner will look for it; **§5.1** moves to self-hosted Whisper and carries the component-separation caveat; **O1** takes all three input paths. **Add `Radford et al. (2023)` to the v6 reference list** — the script flags this but cannot do it safely.

### Graph-architecture audit (requested this session)

Re-checked the 2026-08-18 work against the full graph specification rather than trusting §3b/§3c. **It holds up.** All nine nodes present; Hybrid Map in `variable_methods.yaml`; Conditional Risk Router as a circuit breaker with `branch_trace`; prerequisite-DAG remediation; Checkpointer tied to GDPR Art. 5 and IACS UR E26; five master metrics (FA, IA, UQ, LC, CA); latency projection with the honest 3× caveat; NATO STO-TR-IST-141 / Camossi cited in v6 §4.4. Every state-schema key called for in the specification exists, plus several more.

Three genuine discrepancies found:

1. **Node 2 is not what the specification calls for.** The spec lists node 2 as *Text Normalization & Speaker Parsing*; the built design has *Signal Quality Gate*, with speaker parsing folded into the Input Router. Defensible, but the two documents should not disagree — decide which is canonical.
2. **Node 2 was scoped around ASR confidence**, which no longer exists now audio is out. Rescoped to transcript well-formedness this session.
3. **`research/SMCP_Learning_Module.html` is 32 lines *newer* than the root and `OUTPUTS/` copies** — it has a `goToVar()` deep-link handler for the dashboard's Training Recommendations that the other two lack. §3b assumed all three copies were identical; they are not, and the root copy (the one the dashboard embeds) is the stale one. **Not fixed** — syncing them blindly could change dashboard behaviour. Needs a deliberate look.

---

## 4. Practice/testing material generated this session

- Several short (5–6 line) practice VHF transcripts for manual testing.
- ~70+ real pasted VTS "entering port" transcripts grouped into distinct reusable scenario categories for systematic MVP/dashboard testing.

(These were produced in-chat, not saved to a file — regenerate or ask Franklin to re-paste if needed in the new chat.)

---

## 5. Immediate next steps (pick up here)

In rough priority order:

0. **CRITICAL PATH — Implement Graph Node Abstraction & Hybrid Map** (new, 2026-08-18, second pass). **Everything else in this list is downstream of this.** Before `smcp_analysis/checker.py` is expanded to handle all 36 variables, refactor so that **each variable is a standalone, testable callable that reads the graph `State` and writes back to it**, and run the 36 concurrently with `asyncio.gather`. This is the architectural prerequisite for the entire thesis — the proposal now stakes its RQ1 claim on parallel coverage and measured latency, and neither can be evidenced by a linear evaluator.

   Order of work:
   - **`state.py`** — the Pydantic `SessionState` (schema in `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` §1.6 and `README_GRAPH.md` §5). Do this first; nothing else has a contract until it exists.
   - **`registry.py`** — variable ID → node callable. Becomes the single source of truth for "how many variables are actually implemented".
   - **`nodes/`** — one module per variable. Signature `async def v_x_y(state: SessionState) -> dict`. Reads state, returns a partial update, imports no other node, holds no mutable module globals.
   - **`config/variable_methods.yaml`** — the Hybrid Map. Method per variable (`regex` | `sentence_transformer`), in configuration not code, so it is a reviewable research artefact rather than an implementation detail.
   - **`graph.py`** — ingest → `asyncio.gather` fan-out → deterministic append-and-sort fan-in → route → score.
   - **`router.py`** — the Critical/High/Advisory routing predicate (pure function of the detection set; unit-tested against synthetic hits).

   **Acceptance:** all 36 registered nodes invocable in isolation against a fixture; the existing 11 rules produce *identical* detections before and after; two consecutive full-corpus runs byte-identical; per-node timings logged on every run.

   **Do not skip the reducer's sort key.** 36 concurrent writers merge in completion order, which varies run to run; without `(utterance_id, var_id)` sorting, every diff looks like a regression. See §6.

1. ~~**Fix the variable-count figures.**~~ **Done 2026-07-11.** `WP4.4 Activity guidelines FINAL.docx.md` confirmed as sole main reference; `SMCP_Dashboard_ActionPlan_and_FunctionMap.md`, `SMCP_Dashboard_MVP_Scope.md`, both `SMCP_Dashboard_Functions.html` and `SMCP_Learning_Module.html` copies (root/research/OUTPUTS), and code docstrings (`corpus_mapping.py`, `corpus_taxonomy_mapping.md`) all updated to reference 36. New `Variable_Coverage_Tracker.md` maps all 36 to rules/F1/MVP-dashboard status. `smcp_data/variables.py`'s disconnected 37-item MAYDAY/distress taxonomy flagged as known debt in its docstring, rebuild deferred (Franklin's call). `corpus_mapping.py`'s 39-item WP4.3 corpus codebook left at 39 — it's real Excel-derived data, not a stale figure, and is now clearly annotated as the precursor to WP4.4's 36.
2. ~~**Decide on MVP rule expansion.**~~ **Done 2026-07-11.** V4.2 and V3.1 wired into `mvp/app.py`'s `MVP_RULE_IDS` — MVP is 5 rules, not 3. Getting to 6 would still need pulling in one of the parked/weak rules (V2.5 has the highest F1 of the excluded ones at 0.346, but precision is weak at 0.216) — still a judgment call, not a clear win, left undone.
3. ~~**Decide on MVP "borrow from main" enhancements.**~~ **Done 2026-07-11.** All four shipped: CSV upload tab, the shared `split_speaker_label()` parser (now in `smcp_analysis/text_parsing.py`), the Violation Detail Table, and the Session Timeline chart.
4. ~~**Decide on removing "Top Compliance Gaps"**~~ **Done 2026-07-11.** Removed from the main dashboard's "This Session" tab; heatmap now runs full width in its place.
5. **Refactor engine to Graph Nodes** (new, 2026-08-18). **Before expanding from 11 to 36 rules, the codebase must be restructured so that each rule is an independent graph node.** Today `smcp_analysis/checker.py` evaluates rules as a linear sequence inside one module; adding 25 more rules to that structure hardens a design that cannot meet the project's own stated requirements. Three reasons, in order of how hard they are to work around later:
   - **Latency.** Sequential evaluation costs the sum of all rule runtimes; parallel node execution costs the slowest one. With a semantic layer in the mix that gap is close to an order of magnitude, and it is the difference between a compliance verdict that can inform a VTS intervention and one that arrives after it. This is now a stated architectural claim in the thesis proposal (§5) and both conference abstracts, so the code needs to be able to evidence it.
   - **Measurability.** Article I needs per-variable precision/recall/F1. That is straightforward when each variable is an independently invocable callable against a fixture, and awkward when 36 rules are fused into one evaluator whose intermediate state is shared.
   - **Cost of delay.** Refactoring 11 rules is a 3–4 day job. Refactoring 36 is roughly three times that, on top of having written 25 rules into a shape that then has to be undone.

   Scope: decompose `checker.py` into 36 independent callables under `smcp_analysis/nodes/`, each reading `SessionState` and returning a partial update; add `state.py` (typed state + deterministic append-and-sort reducer on the detections channel), `registry.py` (variable ID → node), `graph.py` (ingest → fan-out → fan-in → route → score), and `router.py` (the Critical/High/Advisory routing predicate). Acceptance: the 11 existing rules produce *identical* detections before and after, and two consecutive full-corpus runs are byte-identical. Full spec in `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` Phase 2 sub-task 2a; backlog row B9 in the Two-Increment Plan.

   **Sequencing against the corpus blocker (now item 6):** independent of each other, doable in either order, but there is an argument for the refactor first — the acceptance test ("identical detections before and after") is far more convincing on the full 2,238-turn corpus, and the per-node timing logs are what the latency claim needs. If the corpus lands first, run the eval harness once on the pre-refactor engine and keep that output as the regression baseline.

6. **Get the real corpus into this project folder and run the held-out eval harness on it.** `dashboard/eval_harness_holdout.py` is built and works (smoke-tested against the 397-turn `maritime_vhf_corpus.xlsx` that's actually in this folder — see `eval_results_holdout_SMOKETEST_397turns.csv`), but the full 2,238-turn `maritime_vhf_corpus_full.xlsx` that every other F1 number in this project comes from is NOT in this Cowork project folder right now. **This is now the top blocker for Article I's deliverable table.** Either point the script at wherever that file lives on Franklin's machine, or copy it into the project folder.
7. Continue Increment 1 remaining engineering (per Two-Increment Plan, engine items 2–4 — none attempted yet): extend rules toward full structurally-detectable variable coverage, fix V1.2 properly (exchange-position context), add the SentenceTransformer semantic layer. Each is a multi-session undertaking in its own right; needs prioritizing with Franklin before starting, not a quick pass. **All three are now downstream of item 5** — after the refactor they are node registrations rather than edits to a shared evaluator.
8. **Re-measure V2.7 and V4.2 on the full corpus** (new, 2026-07-27). Both were corrected this session and verified on the 397-turn subset only. Every other F1 in the project is a full-corpus figure, so until `eval_harness_real.py` is re-run against `maritime_vhf_corpus_full.xlsx` the two sets of numbers cannot be mixed. Update `mvp/app.py`'s `F1_PCT`, `SMCP_Dashboard_MVP_Scope.md`'s tier tables, and `Variable_Coverage_Tracker.md`'s tier list from that single run. **This folds into item 6 — same blocker, same command.**
9. **Consider exchange-level analysis as the next real engineering item** (new, 2026-07-27). Now that the two mismapped rules are fixed, the biggest remaining structural gap is that the engine is per-turn only. Going per-exchange is what unblocks V1.2 *and* Over/Out (#3–4), read-back pairs (#23–24), and completeness (#36) — roughly 6 canonical variables from one change, versus one variable per additional regex. Worth weighing against item 7's semantic layer before starting either. Note that this is one of the few genuine *dependencies* between variables — exchange-level checks consume turn-level outputs — so under the graph architecture it is declared as an edge rather than concealed in call order, which is a cleaner place to put it than the current per-turn loop.

---

## 6. Known environment quirks (for whoever's doing the next round of edits)

- **Bash-mounted files can show stale content after a successful Edit/Write — worse than previously documented, and it's not just `cat`/`wc`.** 2026-07-11: for `mvp/app.py` specifically, after several Edit calls in one session, `bash`, `wc -l`/`wc -c`, `stat`, `python3 open().read()`, and even `python3 mmap.mmap()` all kept returning the exact pre-edit byte count and content (not null-padded, genuinely frozen at the old file's exact byte size — confirmed repeatedly) for the rest of that session, no matter how long we waited or how many more edits were made. **`git add` is affected too** — it silently staged the stale content, confirmed by checking `git show :mvp/app.py` afterwards and seeing the old line count. (`git diff` against the index, oddly, DID print a correct-looking diff reflecting the real edits on a couple of calls — do not trust that either; it wasn't reproduced reliably enough to explain, and `git add` reading stale content is the operationally important fact.) The Read/Edit/Write tools themselves were unaffected and immediately consistent with each other — only the bash sandbox's own view of that specific file was stuck.
  - **Do not trust any bash-side read** (`cat`, `wc`, `python open()`, `py_compile`, `git add`/`git diff`/`git show :file`) **of a file you've edited in-place this session** without first cross-checking it actually changed (e.g. `wc -c` before your first edit, then again after — if the byte count hasn't moved at all despite real edits, you've hit this).
  - **Do not run `git add`/`git commit` in-sandbox on a file you edited in-place this session** — you risk silently committing the stale pre-edit content over Franklin's real history. This session's edits to `mvp/app.py` and `dashboard/app.py` were deliberately left uncommitted for exactly this reason (see git status note in §3) — Franklin needs to review/commit those two files himself once he confirms locally that they're correct, same as the existing `git push` workaround.
  - Verify syntax by reading the whole file back through the Read tool instead (it's authoritative and live). If you actually need to *execute* edited code, a brand-new file written via the Write tool (not Edit, not pre-existing) IS reliably visible to bash immediately — so reconstruct a temp copy that way (this worked for testing `dashboard/eval_harness_holdout.py`, itself a new file, without issue).
  - The previously-documented null-byte-padding workaround (`data.rstrip(b'\x00')`) did not resolve this — this is a different, more severe manifestation of the same underlying mount-caching issue.
- **A stale `.git/index.lock` will block every `git add` / `git commit` indefinitely, including from Franklin's own PowerShell** (confirmed 2026-08-23). A zero-byte `.git/index.lock` dated **Jul 27 20:02** — debris from that session's in-sandbox commits — sat unnoticed for four weeks and made every commit fail with *"Another git process seems to be running in this repository, or the lock file may be stale."* No git process was running. Fix is the bullet below: `mcp__cowork__allow_cowork_file_delete` on the lock path, then `rm -f`. **Check for this first** whenever a commit fails, before assuming anything more interesting is wrong.
- **Office lock files (`~$*.docx` / `.pptx` / `.xlsx`) silently block all writes to those documents.** Bit the 2026-08-22 session (§3e, stale speaker-notes `.docx`) and again on 2026-08-23, where four research documents including the live v6 proposal could not be edited. `find . -name '~$*'` lists them. Anything scripted against `.docx` should **check for the lock file and refuse to run** rather than half-applying a multi-document change — see `research/apply_chatterai_removal_locked_docx.py` for that guard pattern.
- **Git lock files (`.git/index.lock` etc.) can't be `rm`'d directly** in this sandbox — the Cowork folder-protection layer blocks it. Fix: call `mcp__cowork__allow_cowork_file_delete` on the exact lock-file path first, then `rm -f` works.
- **`git push` always fails in-sandbox** (`could not read Username for 'https://github.com'`) — no stored credentials. This is expected, not a bug. Normally: commit in-sandbox, then have Franklin run `git push` on his own machine with his PAT. **Caveat as of 2026-07-11:** only safe to commit in-sandbox for files that weren't edited in-place earlier in the same session (new files are fine, per the bullet above) — if in doubt, skip the in-sandbox commit and let Franklin do both the commit and the push locally.
- Never request credentials/tokens from Franklin directly; never store raw operator identity anywhere — always pseudonymize before persistence.
- **The graph refactor is unusually well-suited to this sandbox's file-staleness quirk — use that deliberately** (added 2026-08-18). Per the bullets above, files *edited in place* can show stale content to every bash-side reader for the rest of a session, while **brand-new files written via the Write tool are reliably visible to bash immediately**. The node-per-file layout means the refactor is almost entirely new-file creation (`smcp_analysis/state.py`, `registry.py`, `graph.py`, `router.py`, and one file per variable under `nodes/`), with `checker.py` reduced to a thin shim. Do it that way on purpose: write the new modules fresh rather than progressively gutting `checker.py` in place, and the work stays executable and testable in-sandbox throughout. Leave the final deletion of the old code paths in `checker.py` as a single edit at the very end of the session, after tests pass.
- **Orchestration is `asyncio.gather`, and the engine is decoupled from Streamlit — which sidesteps the mount issues above** (added 2026-08-18, second pass). The 36 variable nodes are coordinated with `asyncio.gather` in `smcp_analysis/graph.py`. The important consequence for anyone working in this sandbox: **the graph engine runs as a standalone backend service, not inside the Streamlit process.** That decoupling was already required for testability (Phase 1 item 1), and it also means the bash-mount staleness documented above does not affect graph logic — the engine can be exercised with `python -m smcp_analysis.graph` or `pytest` against fixture transcripts, with no Streamlit import and no UI in the loop. Two practical notes: (1) if you drive the graph from Streamlit during development, wrap the entry point in `asyncio.run()` at the boundary rather than making UI callbacks async — Streamlit's execution model and a live event loop interact badly; (2) `asyncio.gather` gives concurrency, not parallelism, so it is the right tool for the embedding-batch and I/O-bound work but does **not** help CPU-bound regex across cores. If per-node timings show the regex nodes are the bottleneck rather than the semantic batch, move them to a `ProcessPoolExecutor` behind the same interface — the node contract does not change, only the executor does.
- **Concurrent nodes make detection ordering non-deterministic unless the reducer sorts** (added 2026-08-18). When 36 nodes write to the same `detections` channel in parallel, merge order follows completion order, which varies run to run. The eval harness then reports diffs between two runs of identical code on identical input. The reducer must apply an explicit sort key — `(utterance_index, variable_id)` — before returning. Treat "two consecutive full-corpus runs are byte-identical" as a standing regression test, not a one-off check: any future node that writes to a shared channel without a deterministic reducer reintroduces this silently, and it will present as a rule-accuracy regression rather than an ordering artefact.
- **`.docx` edits this session were made with `python-docx` in-sandbox, not the Write tool** (added 2026-08-18). That path worked cleanly and every file was verified by re-parsing it in a fresh process afterwards. Use the same approach next time — clone an existing paragraph's XML to preserve run formatting rather than adding bare runs, or the inserted text loses the Arial/size styling the rest of the document uses.
- **⚠ No `.docx` in this project is under version control.** `.gitignore` line 51 is a blanket `*.docx`, so `git status` shows nothing when a Word document changes and `git checkout` cannot restore one. This was discovered while verifying this session's work. Practical consequences: (1) **there is no revert path for a bad docx edit** — always copy the file before modifying it; (2) the research documents in `research/` exist only on Franklin's disk and whatever is synced to OneDrive/Cowork, so they are not protected by the repo's history at all. Pre-edit copies of the four research documents and the Function Map HTML were preserved to **`research/_pre_graph_backup_2026-08-18/`** (`*.PRE-GRAPH.docx`) before this session's changes — note that folder is itself gitignored, so treat it as disposable-but-useful, not as a durable archive. `SMCP_Dashboard_Usability_and_Functionality.docx` was edited *after* the backup was taken and has no pre-edit copy; its changes were small and are itemised in §3b. **Worth deciding deliberately:** either drop the blanket `*.docx` ignore so the research documents get history, or set up a real backup for `research/`. Right now they have neither.

---

## 7. The two-article plan (added 2026-08-18)

The thesis is **article-based**: an introductory synthesis chapter, two conference papers, and a concluding synthesis. Anyone picking up this project needs to know which article a given piece of work serves, because that determines whether it is on the critical path.

> **Unconfirmed:** the article-based format itself is still flagged in the proposal as "to be confirmed with the TalTech programme coordinator and supervisor." This has been carried as an open item since v5 was written. It should be closed before October, because the whole build sequence is arranged around it.

### The split — **rescoped 2026-08-18 (second pass)**

| | **Article I** | **Article II** |
|---|---|---|
| **Answers** | RQ1 — **architectural feasibility** | RQ2 — risk stratification + operational validity |
| **Subject** | The hybrid graph compliance analysis layer | The dashboard, its risk layer, and its escalation behaviour |
| **Core deliverable** | **Coverage** (all 36 execute, well-formed output), **latency benchmarks** (parallel vs. forced-serial, distribution not just mean), **structured-output conformance**, **determinism**, **routing correctness** | SUS scores, thematic analysis of expert review, and case-by-case agreement between expert and system escalation judgements |
| **Built by** | Increment 1 (graph engine, hybrid map, persistence) | Increment 2 (router, remediation DAG, dashboard, validation instrument, EU hosting) |
| **Target venue** | Not yet decided — develop the paper first | Not yet decided — develop the paper first |
| **Blocking dependency** | The graph refactor (§5 item 0). **The full corpus is no longer blocking** — see below | The expert validation interface must exist *before* expert sessions are scheduled |
| **Explicitly NOT claimed** | Precision, recall, or F1 against human-annotated ground truth | Statistical generalisation from a small purposive panel |

### ⚠ The validation rescoping — read this before touching Article I

**Decision taken 2026-08-18 (Franklin's call, on methodological grounds):** Article I no longer claims statistical detection accuracy. It claims *architectural feasibility*. Accuracy is reframed as **operational validity** and assessed by expert qualitative review (SUS + thematic analysis) in Article II.

The argument, as written into Proposal v6 §4.5:

1. No reference corpus annotated at the granularity of all 36 WP4.4 variables exists, and building one properly (multiple coders, IRR, adjudication across 36 categories) is a research programme in itself.
2. Criterion validity against human annotation establishes agreement with *those coders*, which is only as strong as their own construct validity — and WP4.4 has documented internal ambiguity (the Theme 1 count, the Theme 5 labelling).
3. For a decision-support instrument the operative question is whether practitioners judge the flagged gaps to be the gaps that matter, and whether the system escalates what a competent assessor would escalate. That is operational validity, and in a DBR frame expert evaluation of a designed artefact is an established validation approach rather than a fallback.

**What this changes in practice:**

- The full 2,238-turn corpus is **no longer a blocking dependency for Article I** (this was the top blocker for six weeks; it isn't any more).
- `eval_harness_holdout.py` and the existing F1 figures are **not deleted**. They become internal engineering regression signal — they tell you when a rule change made things worse — and may appear in an Article I appendix as evidence of implementation soundness. They are not the basis of any thesis claim.
- What *does* become blocking is per-node timing instrumentation and the determinism check, because those are now the headline results.

**The residual risk, stated honestly.** A technically-minded examiner may ask "how do you know the detection is correct?" and the answer has to be crisp: *we don't claim criterion-related accuracy; we claim full coverage within a measured latency envelope, with well-formed reproducible output, and we establish operational validity by expert judgement.* Proposal v6 §8.2 states this limitation explicitly rather than leaving it to be discovered. **Confirm the framing with the supervisor in writing before October** — it is the single most consequential open item in this project, and it is cheap to confirm now and expensive to discover late. The documented fallback: add a reduced-scope accuracy study on a handful of high-frequency variables rather than all 36.

### What graph engineering changed about this split

The architecture is a **shared antecedent of both papers**, described once in the introductory synthesis chapter and referenced by each. Two conference papers each restating the same system design reads as padding, and reviewers notice. The clean division:

- **Article I reports the nodes** — that all 36 execute in parallel, how long that takes, and that the output is structured, schema-conformant and reproducible.
- **Article II reports the layer above them** — the conditional routing edge, tier assignment, IALA V-103 mapping, prerequisite-DAG remediation, and whether experts trust what the system escalates.

This gives Article II a sharper claim than "we built a dashboard and ran a SUS." The routing edge is a falsifiable design decision — that a compliance system should *escalate* a Critical detection rather than average it — and the expert protocol tests it directly. Because the predicate is inspectable and every branch is recorded in `branch_trace`, expert disagreement is diagnostic (traceable to a specific variable and threshold) rather than merely negative.

### Sequencing

Article I must land before Article II can be written honestly, since Article II's risk layer consumes Article I's detections. Proposal v6 timeline: engine Oct 2026 → feasibility evaluation and Article I draft Nov–Dec 2026 → dashboard and expert validation Jan–Feb 2027 → Article II draft Mar 2027.

Note also the near-term publication pressure visible in the concept note: the IMLA31 / IMEC36 full-paper deadline is **15 August 2026** with the conference in Le Havre 27–30 October 2026, and the DigiMar stakeholder presentation was scheduled for August 2026. Both dates sit *before* the proposal's own Article I drafting window, so the IMLA31 paper is effectively an early-stage report of work in progress rather than Article I in final form. Check with Franklin how those two tracks are meant to relate — it is the one place where the publication plan and the build timeline are not obviously consistent.

---

## 8. Suggested first message for the new chat

> "Continuing the SMCP Dashboard project — read `HANDOVER.md` in the project folder for full context. Let's start with [pick one of the items in §5]."

**Recommended pick right now: §5 item 0 — the graph node abstraction and Hybrid Map.**

It is unambiguously the critical path after the 2026-08-18 rescoping. Everything Article I now claims — 36-variable coverage, measured parallel latency, structured reproducible output — is a property of that refactor, and none of it can be evidenced by the current linear evaluator. It is also cheapest now, at 11 rules rather than 36.

Order within item 0: `state.py` → `registry.py` → `nodes/` → `config/variable_methods.yaml` → `graph.py` → `router.py`.

Two things that used to be top priority and no longer are: the full corpus (§5 item 6) stopped being a blocker when Article I stopped claiming F1 — still worth having for regression signal, no longer gating; and re-measuring V2.7 / V4.2 (§5 item 8) is now engineering hygiene rather than a publication dependency.

**One non-code item that should happen this month regardless:** get the supervisor's written confirmation of the Article I rescoping (§7). It costs an email and it de-risks the whole thesis.

Before starting a new coding pass, also do a quick `streamlit run mvp/app.py` (and `streamlit run dashboard/app.py`) smoke test locally — the 2026-07-11 second-pass changes (§3) were verified by careful manual read-through rather than an automated `py_compile`/run in-sandbox, because of the bash-mount staleness issue in §6. They should be correct, but a real local run is the first thing worth doing to confirm before building further on top.

**Presentation track (§3d/§3e) is done and off the critical path** — the deck, animation, and two-tier speaker notes are all finalised and validated. Nothing there needs attention unless Franklin comes back from a rehearsal with feedback, or wants the stale `.docx` regenerated once Word is closed (§3e). Don't re-open that folder proactively — pick up §5 item 0 instead.
