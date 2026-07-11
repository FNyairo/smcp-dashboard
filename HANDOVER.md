# SMCP Compliance Dashboard — Handover Note

**Prepared for:** Franklin Nyairo
**Date:** 2026-07-11 (updated same day — see §3 "2026-07-11, second pass" and §5)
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

## 4. Practice/testing material generated this session

- Several short (5–6 line) practice VHF transcripts for manual testing.
- ~70+ real pasted VTS "entering port" transcripts grouped into distinct reusable scenario categories for systematic MVP/dashboard testing.

(These were produced in-chat, not saved to a file — regenerate or ask Franklin to re-paste if needed in the new chat.)

---

## 5. Immediate next steps (pick up here)

In rough priority order:

1. ~~**Fix the variable-count figures.**~~ **Done 2026-07-11.** `WP4.4 Activity guidelines FINAL.docx.md` confirmed as sole main reference; `SMCP_Dashboard_ActionPlan_and_FunctionMap.md`, `SMCP_Dashboard_MVP_Scope.md`, both `SMCP_Dashboard_Functions.html` and `SMCP_Learning_Module.html` copies (root/research/OUTPUTS), and code docstrings (`corpus_mapping.py`, `corpus_taxonomy_mapping.md`) all updated to reference 36. New `Variable_Coverage_Tracker.md` maps all 36 to rules/F1/MVP-dashboard status. `smcp_data/variables.py`'s disconnected 37-item MAYDAY/distress taxonomy flagged as known debt in its docstring, rebuild deferred (Franklin's call). `corpus_mapping.py`'s 39-item WP4.3 corpus codebook left at 39 — it's real Excel-derived data, not a stale figure, and is now clearly annotated as the precursor to WP4.4's 36.
2. ~~**Decide on MVP rule expansion.**~~ **Done 2026-07-11.** V4.2 and V3.1 wired into `mvp/app.py`'s `MVP_RULE_IDS` — MVP is 5 rules, not 3. Getting to 6 would still need pulling in one of the parked/weak rules (V2.5 has the highest F1 of the excluded ones at 0.346, but precision is weak at 0.216) — still a judgment call, not a clear win, left undone.
3. ~~**Decide on MVP "borrow from main" enhancements.**~~ **Done 2026-07-11.** All four shipped: CSV upload tab, the shared `split_speaker_label()` parser (now in `smcp_analysis/text_parsing.py`), the Violation Detail Table, and the Session Timeline chart.
4. ~~**Decide on removing "Top Compliance Gaps"**~~ **Done 2026-07-11.** Removed from the main dashboard's "This Session" tab; heatmap now runs full width in its place.
5. **Get the real corpus into this project folder and run the held-out eval harness on it.** `dashboard/eval_harness_holdout.py` is built and works (smoke-tested against the 397-turn `maritime_vhf_corpus.xlsx` that's actually in this folder — see `eval_results_holdout_SMOKETEST_397turns.csv`), but the full 2,238-turn `maritime_vhf_corpus_full.xlsx` that every other F1 number in this project comes from is NOT in this Cowork project folder right now. **This is now the top blocker for Article I's deliverable table.** Either point the script at wherever that file lives on Franklin's machine, or copy it into the project folder.
6. Continue Increment 1 remaining engineering (per Two-Increment Plan, engine items 2–4 — none attempted yet): extend rules toward full structurally-detectable variable coverage, fix V1.2 properly (exchange-position context), add the SentenceTransformer semantic layer. Each is a multi-session undertaking in its own right; needs prioritizing with Franklin before starting, not a quick pass.

---

## 6. Known environment quirks (for whoever's doing the next round of edits)

- **Bash-mounted files can show stale content after a successful Edit/Write — worse than previously documented, and it's not just `cat`/`wc`.** 2026-07-11: for `mvp/app.py` specifically, after several Edit calls in one session, `bash`, `wc -l`/`wc -c`, `stat`, `python3 open().read()`, and even `python3 mmap.mmap()` all kept returning the exact pre-edit byte count and content (not null-padded, genuinely frozen at the old file's exact byte size — confirmed repeatedly) for the rest of that session, no matter how long we waited or how many more edits were made. **`git add` is affected too** — it silently staged the stale content, confirmed by checking `git show :mvp/app.py` afterwards and seeing the old line count. (`git diff` against the index, oddly, DID print a correct-looking diff reflecting the real edits on a couple of calls — do not trust that either; it wasn't reproduced reliably enough to explain, and `git add` reading stale content is the operationally important fact.) The Read/Edit/Write tools themselves were unaffected and immediately consistent with each other — only the bash sandbox's own view of that specific file was stuck.
  - **Do not trust any bash-side read** (`cat`, `wc`, `python open()`, `py_compile`, `git add`/`git diff`/`git show :file`) **of a file you've edited in-place this session** without first cross-checking it actually changed (e.g. `wc -c` before your first edit, then again after — if the byte count hasn't moved at all despite real edits, you've hit this).
  - **Do not run `git add`/`git commit` in-sandbox on a file you edited in-place this session** — you risk silently committing the stale pre-edit content over Franklin's real history. This session's edits to `mvp/app.py` and `dashboard/app.py` were deliberately left uncommitted for exactly this reason (see git status note in §3) — Franklin needs to review/commit those two files himself once he confirms locally that they're correct, same as the existing `git push` workaround.
  - Verify syntax by reading the whole file back through the Read tool instead (it's authoritative and live). If you actually need to *execute* edited code, a brand-new file written via the Write tool (not Edit, not pre-existing) IS reliably visible to bash immediately — so reconstruct a temp copy that way (this worked for testing `dashboard/eval_harness_holdout.py`, itself a new file, without issue).
  - The previously-documented null-byte-padding workaround (`data.rstrip(b'\x00')`) did not resolve this — this is a different, more severe manifestation of the same underlying mount-caching issue.
- **Git lock files (`.git/index.lock` etc.) can't be `rm`'d directly** in this sandbox — the Cowork folder-protection layer blocks it. Fix: call `mcp__cowork__allow_cowork_file_delete` on the exact lock-file path first, then `rm -f` works.
- **`git push` always fails in-sandbox** (`could not read Username for 'https://github.com'`) — no stored credentials. This is expected, not a bug. Normally: commit in-sandbox, then have Franklin run `git push` on his own machine with his PAT. **Caveat as of 2026-07-11:** only safe to commit in-sandbox for files that weren't edited in-place earlier in the same session (new files are fine, per the bullet above) — if in doubt, skip the in-sandbox commit and let Franklin do both the commit and the push locally.
- Never request credentials/tokens from Franklin directly; never store raw operator identity anywhere — always pseudonymize before persistence.

---

## 7. Suggested first message for the new chat

> "Continuing the SMCP Dashboard project — read `HANDOVER.md` in the project folder for full context. Let's start with [pick one of the items in §5]."

**Recommended pick right now:** §5 item 5 — get `maritime_vhf_corpus_full.xlsx` into the project folder (or tell the new chat where it lives on your machine) and run `dashboard/eval_harness_holdout.py` against it. That's the one remaining piece standing between where the project is today and Article I's actual deliverable table.

Before starting a new coding pass, also do a quick `streamlit run mvp/app.py` (and `streamlit run dashboard/app.py`) smoke test locally — the 2026-07-11 second-pass changes (§3) were verified by careful manual read-through rather than an automated `py_compile`/run in-sandbox, because of the bash-mount staleness issue in §6. They should be correct, but a real local run is the first thing worth doing to confirm before building further on top.
