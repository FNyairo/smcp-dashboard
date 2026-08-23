# SMCP Dashboard — Variable Coverage Tracker

**Prepared for:** Franklin Nyairo
**Date:** 2026-07-11
**Canonical reference:** `WP4.4 Activity guidelines FINAL.docx.md`, Annex 7.1 "Updated Maritime Communication Risk Aspects" — **36 risk aspects across 7 themes.** This is now the single main-reference variable list for the whole project. `UPDATED-Maritime Communication Risk Impact Score.docx.md` is superseded (marked as such in that file) — do not use it as a source going forward.

**Purpose:** map every one of the 36 canonical WP4.4 variables to (a) the raw WP4.3 corpus annotation code it descends from, (b) the `smcp_checker.py` rule that detects it today, if any, (c) its measured F1 where benchmarked, and (d) whether it's wired into the MVP, wired into the main dashboard only, or has no automatic check at all. Use this table to decide what to build next — it replaces scattered mentions across `SMCP_Dashboard_ActionPlan_and_FunctionMap.md`, `SMCP_Dashboard_MVP_Scope.md`, and `HANDOVER.md`.

---

## Summary

| Bucket | Count | Detail |
|---|---|---|
| **Total canonical variables (WP4.4)** | **36** | 7 themes — see below |
| **Wired into MVP today (2026-07-11)** | **8** | V1.1, V2.1, V4.3 (×2 items) core + V4.2 (×3 items), V3.1 (×1 item) borderline — MVP is now 5 rules, not 3 |
| Implemented in main dashboard only, parked/excluded (weak or near-zero F1) | 10 | V1.2, V2.5 (×6 items), V2.7, V5.2, V5.3 |
| No automatic rule at all | 18 | needs semantic layer, audio pipeline, or exchange-level analysis |
| Rules implemented with **no clean 1:1 WP4.4 mapping** | 1 | V5.1 (only fires on joint phrase "OVER AND OUT" — doesn't cleanly answer either "Over" or "Out" as separate WP4.4 items) |

Rule tiers (F1 on the 2,238-turn annotated corpus, per `HANDOVER.md` §3):
- **Core (MVP):** V1.1 (0.995), V4.3 (0.972), V2.1 (0.791)
- **Borderline (wired into MVP 2026-07-11 — HANDOVER.md §5 item 2):** V4.2 (0.264), V3.1 (0.226). Reported honestly: these F1 numbers are genuinely weak, the UI does not hide that.
- **Parked/excluded:** V1.2 (0.005), V2.5 (0.346, precision 0.216), V2.7 (0.106), V5.2 / V5.3 (≈0)

> **⚠ The tier list above is pre-2026-07-27 and is stale for V2.7 and V4.2.**
> Both rules were corrected on 2026-07-27 (see the session section at the
> bottom of this file). On the 397-turn `maritime_vhf_corpus.xlsx`:
> **V2.7 F1 0.133 → 0.983** and **V4.2 F1 0.206 → 0.930**, lifting engine-wide
> MICRO F1 **0.615 → 0.825**. The tier list is deliberately left unedited
> because every number in it is a *full-corpus* figure and the new numbers are
> *subset* figures — they are not interchangeable. Re-run
> `dashboard/eval_harness_real.py` against `maritime_vhf_corpus_full.xlsx`
> and replace the whole tier list from that single source when it is available.

---

## Full 36-variable table

Legend — **MVP:** ✅ wired · ⛔ not in MVP. **Dashboard:** ✅ implemented (may be weak) · ⛔ no rule.

### Theme 1: Message Structure — header says "(5)", only 4 items actually listed in WP4.4 Annex 7.1 (confirmed across both source docs — an open gap in the underlying framework, not a transcription error)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 1 | State addressee | STATE ADDRESSEE | V1.2 | 0.005 | ⛔ | ✅ (parked) | Needs exchange-position context (is this the opening turn?) — real engineering item, not a regex fix |
| 2 | This is / Identify calling station | IDENTIFY CALLING STATION (This is) | V1.1 | **0.995** | ✅ | ✅ | Core rule, strongest performer |
| 3 | Over | USE OF OVER | — | n/a | ⛔ | ⛔ | V5.1 exists but only fires on "OVER AND OUT" jointly — says nothing about OVER alone |
| 4 | Out | USE OF OUT | — | n/a | ⛔ | ⛔ | Same V5.1 caveat as above |

### Theme 2: Message Markers (7)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 5 | Question | MESSAGE MARKERS: QUESTION | V2.1 | **0.791** | ✅ | ✅ | Core rule |
| 6 | Answer | MESSAGE MARKERS: ANSWER | V2.5 | 0.346 | ⛔ | ✅ (parked) | Precision weak at 0.216 |
| 7 | Instruction | MESSAGE MARKERS: INSTRUCTION | V2.5 | 0.346 | ⛔ | ✅ (parked) | Same shared rule |
| 8 | Advice | MESSAGE MARKERS: ADVICE | V2.5 | 0.346 (nominal) | ⛔ | ✅ (buggy) | **Bug:** V2.5's regex checks "ADVISE" (verb), not "ADVICE" (the SMCP noun marker) — effectively non-functional for this specific item |
| 9 | Information | MESSAGE MARKERS: INFORMATION | V2.5 | 0.346 | ⛔ | ✅ (parked) | Same shared rule |
| 10 | Request | MESSAGE MARKERS: REQUEST | V2.5 | 0.346 | ⛔ | ✅ (parked) | Same shared rule |
| 11 | Warning | MESSAGE MARKERS: WARNING | V2.5 | 0.346 | ⛔ | ✅ (parked) | Same shared rule |

*Note: the raw WP4.3 corpus also codes an 8th marker sub-type, "INTENTION," that WP4.4's Theme 2 dropped — not one of the 36.*

### Theme 3: Sentence Structure (4)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 12 | Fully worded questions | FULLY WORDED QUESTIONS | — | n/a | ⛔ | ⛔ | Needs grammatical/semantic judgement — candidate for the planned SentenceTransformer layer |
| 13 | Fully worded answers | FULLY WORDED ANSWER | — | n/a | ⛔ | ⛔ | Same — semantic layer candidate |
| 14 | Subject + verb + object | USE OF S+V+O/AD STRUCTURE | — | n/a | ⛔ | ⛔ | Needs POS tagging / dependency parse — semantic layer candidate |
| 15 | Simple sentences | SIMPLE SENTENCE | V3.1 | 0.226 | ✅ | ✅ (borderline) | Word-count (≤40 words) proxy only — not a true single-idea-per-sentence check. Wired into MVP 2026-07-11 |

### Theme 4: Unrecommended Practices (7)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 16 | Modal verbs | USE OF MODAL VERBS | V2.7 | **0.983** ⁽ˢᵘᵇˢᵉᵗ⁾ | ⛔ | ✅ **fixed 2026-07-27** | Was 0.106. Rule had **inverted polarity** (flagged the *absence* of an intention marker; the corpus codes modal verbs as a discouraged practice, violated when *present*) **and** the wrong lexicon. Rewritten as a modal-verb-present check. See caveat below — this variable is definitionally lexical, so high F1 is expected rather than impressive |
| 17 | Won't | USE OF ABBREVIATED FORMS (WON'T) | V4.3 | **0.972** | ✅ | ✅ | Core rule |
| 18 | Abbreviated forms | USE OF ABBREVIATED FORMS (other: 'll, 're) | V4.3 | 0.972 | ✅ | ✅ | Same core rule |
| 19 | Roger | USE OF PROWORDS: Roger (that) | V4.2 | 0.264 | ✅ | ✅ (borderline) | Direction matches — non-standard, correctly flagged. Wired into MVP 2026-07-11 |
| 20 | Copy that (copied) | USE OF PROWORDS: Copy (that) | V4.2 | 0.264 | ✅ | ✅ (borderline) | Same rule. Wired into MVP 2026-07-11 |
| 21 | Use of local language | USE OF LOCAL LANGUAGE | — | n/a | ⛔ | ⛔ | Needs language-ID on the transcript |
| 22 | Forms of politeness | FORMS OF POLITENESS | V4.2 | **0.930** ⁽ˢᵘᵇˢᵉᵗ⁾ | ✅ | ✅ **fixed 2026-07-27** | Was 0.264 nominal / recall 0.120. V4.2 never checked "please"/"thank you"/greetings at all — yet this single item is **150 of V4.2's 152 gold violations (98.7%)**, so the rule was blind to almost its entire label set. Politeness lexicon added; recall 0.120 → 0.933 |

### Theme 5: Prowords and Preventing Ambiguity (8)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 23 | Read back instructions | USE OF PROWORDS: Read back | — | n/a | ⛔ | ⛔ | Not implemented |
| 24 | Read back advice | USE OF PROWORDS: Read back | — | n/a | ⛔ | ⛔ | Not implemented (shares corpus source with #23) |
| 25 | Repeat | USE OF PROWORDS: Repeat | — | n/a | ⛔ | ⛔ | Only *misuse* of retransmission requests is caught, via V5.2 — a different corpus variable (Say again) |
| 26 | Say again | USE OF PROWORDS: Say again | V5.2 | ≈0 | ⛔ | ✅ (parked) | Too rare in corpus to report reliably |
| 27 | Read back | USE OF PROWORDS: Read back | — | n/a | ⛔ | ⛔ | Not implemented |
| 28 | Understood | USE OF PROWORDS: Understood | — | n/a | ⛔ | ⛔ | Not implemented |
| 29 | Stand by | USE OF PROWORDS: Stand by | — | n/a | ⛔ | ⛔ | Not implemented |
| 30 | Recieved [sic — source doc spelling] | USE OF PROWORDS: Received | — | n/a | ⛔ | ⛔ | Not implemented. Note: WP4.4's own operational definition for this row describes the proword "UNDERSTOOD," not "RECEIVED" — a labeling inconsistency in the source document (see Known Issues below); doesn't affect the count of 8 |

### Theme 6: Communication Codes (2)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 31 | Alphabet | USE OF MARINE ALPHABET | — | n/a | ⛔ | ⛔ | Declared as "V6.2" in the disconnected `smcp_data/variables.py` taxonomy but never actually implemented in `smcp_checker.py`'s 11-rule inventory |
| 32 | Digits | SPELLING OUT DIGITS SEPARATELY | V5.3 | ≈0 | ⛔ | ✅ (parked) | Inverse/complementary framing vs. the corpus annotation (rule flags compound number words; corpus marks correct digit-by-digit usage) |

### Theme 7: Communication Style (4)

| # | Risk Aspect | Corpus source (WP4.3) | Rule | F1 | MVP | Dashboard | Note |
|---|---|---|---|---|---|---|---|
| 33 | Formality | FORMAL TONE OF COMMUNICATION APPROPRIATE | — | n/a | ⛔ | ⛔ | Manual assessment only |
| 34 | Pace | PACE OF SPEAKING APPROPRIATE | — | n/a | ⛔ | ⛔ | Requires audio — no ASR/audio pipeline exists yet |
| 35 | Clarity | CLARITY OF SPEECH APPROPRIATE | — | n/a | ⛔ | ⛔ | Requires audio |
| 36 | Completeness | COMPLETENESS OF COMMUNICATION | — | n/a | ⛔ | ⛔ | Evaluated at whole-exchange level in the corpus, not per-turn — structurally out of scope until exchange-level analysis exists |

---

## Known issues in the source framework (carried forward from `HANDOVER.md`, not silently resolved)

1. **Theme 1 header/list mismatch:** WP4.4 Annex 7.1 labels Theme 1 "Message Structure (5)" but only lists 4 items (State addressee, This is/Identify, Over, Out). Confirmed identical in both source docs before the second was superseded — this is a gap in the underlying framework, not a copy error. The total of 36 already accounts for the *actual* 4, not the claimed 5.
2. **Theme 5 row 30 labeling inconsistency:** the risk aspect name is "Recieved" (sic) but its operational definition describes the proword "UNDERSTOOD." Doesn't change the count of 8 items in Theme 5.
3. **Corpus taxonomy is a superset, not a duplicate:** the raw WP4.3 annotation codebook (`corpus_mapping.py`, `corpus_taxonomy_mapping.md`) has 39 real annotated variables — 3 more than WP4.4's 36. The extras (MESSAGE MARKERS: INTENTION; a Theme-3-adjacent SPELLING OUT DIGITS entry distinct from Theme 6; a duplicate FULLY WORDED REPETITION split into instruction/advice) were dropped or merged when WP4.4 consolidated the risk matrix. Left as 39 in that file — it reflects a real Excel column count, not a stale figure.
4. **`smcp_data/variables.py` is disconnected debt, not touched in this pass:** it defines 37 variables about MAYDAY/PAN-PAN/SECURITÉ distress-call structure — unrelated content to WP4.4's 36 risk aspects — and its rule IDs (V1.1, V2.1, V4.2...) collide with the real IDs used elsewhere for different concepts. Flagged in the file's docstring; needs a deliberate rebuild, tracked as a follow-up task.
5. **V5.1 is an 11th implemented rule with no clean single-item mapping** to either "Over" (#3) or "Out" (#4) — it only fires on the specific joint phrase "OVER AND OUT."

---

## What this changes about existing decisions

- **MVP rule expansion (HANDOVER.md §5, item 2) — DONE 2026-07-11:** wired V4.2 and V3.1 into `mvp/app.py`'s `MVP_RULE_IDS` — no new engineering, both rules were already implemented and evaluated. MVP coverage went from 4/36 to 8/36 canonical variables, across 5 rules instead of 3.
- **"28 of 39 corpus variables with no rule" (old MVP Scope line):** corrected. Against the canonical 36, it's **18 of 36 with no automatic rule at all** (see Summary table above).

---

## 2026-07-11 session — done this pass

1. **MVP rule expansion** (this file's item above) — done, no new engineering.
2. **MVP "borrow from main" enhancements** (HANDOVER.md §5 item 3) — done: CSV upload tab, shared `split_speaker_label()` parser (moved to `smcp_analysis/text_parsing.py` so both apps import the same function instead of duplicating the regex), a Violation Detail Table, and a Session Timeline chart (the MVP's first chart-based visual) all added to `mvp/app.py`.
3. **Removed "Top Compliance Gaps"** from the main dashboard's This Session tab (HANDOVER.md §5 item 4) — it duplicated the Violation Detail Table (row-level) and the Compliance Heatmap (aggregate-level) without adding a new axis of information. The heatmap now runs full width in that slot.
4. **Held-out eval harness built** (`dashboard/eval_harness_holdout.py`, Two-Increment Plan Increment 1, engine item 5 / MVP Scope "Immediate next 3 steps" item 2) — reproducible seeded 80/20 train/holdout split, scores each slice separately, writes a CSV. **Ran successfully as a mechanism smoke test against the 397-turn `maritime_vhf_corpus.xlsx`** that's actually present in this project folder (see `eval_results_holdout_SMOKETEST_397turns.csv`) — **NOT the real Article I numbers**, since the full 2,238-turn `maritime_vhf_corpus_full.xlsx` that `eval_results_real_after_fix.csv` was generated from is not in this folder (likely only on Franklin's own machine). Franklin: point the script at that file (or drop it into the project folder) to get the real holdout table — see the script's own docstring for the exact command and a second caveat about why this still isn't a true blind test (the rules were tuned by inspecting this same corpus).
5. **Not attempted this pass — remains open** (Two-Increment Plan Increment 1, engine items 2–4): extending rule coverage beyond 11 rules, fixing V1.2's exchange-position context properly, and the SentenceTransformer semantic layer. These are substantial, multi-session engineering/research undertakings in their own right (see the Two-Increment Plan's own description of each) and weren't rushed in this pass to avoid introducing unverified changes to the evaluated engine. Worth a dedicated session each, prioritized with Franklin.

---

## 2026-07-27 session — rule-noise fix (V2.7, V4.2)

**All numbers below are measured on the 397-turn `maritime_vhf_corpus.xlsx`
(294 annotated VTS turns) — the only corpus in this project folder.** They are
not directly comparable to the full-corpus figures elsewhere in this file.

### Method — a new diagnostic that should be kept

The starting question was "why are these rules noisy," but scoring alone
couldn't answer it. What did was reading the gold annotations' **Expected**
column per corpus variable and asking whether each variable is a *required*
behaviour (Expected=1, violated when absent) or a *discouraged* one
(Expected=0, violated when present). A checker rule has exactly one polarity;
if it disagrees with its mapped variable, no amount of regex tuning can fix it.

That check is worth re-running whenever a rule is added or remapped. It found
two genuine defects immediately and also confirmed two non-defects (V2.1 and
V2.5 legitimately show "MIXED" Expected values — the annotators coded
per-turn applicability for message markers, which is correct, not drift).

### Result

| Rule | Before | After | What was actually wrong |
|---|---|---|---|
| **V2.7** | F1 0.133 (P 0.089, R 0.263) | **F1 0.983** (P 0.966, R 1.000) | **Inverted polarity + wrong lexicon.** Flagged the *absence* of an intention marker; the mapped variable (`modal_verbs`) is Expected=0 on all 294 annotated turns, i.e. violated when a modal is *present*. Rewritten accordingly. Was the engine's single largest false-positive source (154 FP). |
| **V4.2** | F1 0.206 (P 0.720, R 0.120) | **F1 0.930** (P 0.927, R 0.933) | **Missing 98.7% of its own gold signal.** `forms_of_politeness` supplies 150 of V4.2's 152 violations, and the rule explicitly excluded politeness forms on the editorial judgement that they are "not operationally harmful." The corpus does not share that judgement — it codes them Expected=0. Rule now follows the annotation scheme it is scored against. |
| **Engine MICRO** | 0.615 | **0.825** | — |

Held-out check (`dashboard/eval_harness_holdout.py`, seed 42, 80/20):
train MICRO F1 0.827 vs holdout 0.816 — **delta −0.01**, so the gain is not a
fit to the training slice. Per-rule holdout: V2.7 0.957, V4.2 0.943. Saved as
`dashboard/eval_results_holdout_397turns_AFTER_rulefix.csv` (the pre-fix
`..._SMOKETEST_397turns.csv` is kept alongside it for comparison).

### Honest caveats — do not overclaim these numbers

1. **V2.7's recall of 1.000 is not a strong result, it is a tautology-adjacent
   one.** "Use of modal verbs" is a *definitionally lexical* variable: an
   annotator marking it is, in effect, running a word list. A regex that
   reproduces that word list will score near-perfectly by construction. The
   defensible claim is "this variable is fully rule-detectable," **not** "the
   engine detects it well."
2. **V4.2's residual 11 FP / 10 FN are annotator-boundary cases, not rule
   failures.** "Vessel. Station VTS. Good morning." is gold-compliant while
   "Vessel. Station VTS. Morning. Morning." is a gold violation. Chasing these
   would be fitting to labelling noise.
3. **Neither number is a blind test.** Same caveat as everything else in this
   project: the rules were written and tuned by inspecting this corpus.
4. **Both must be re-measured on `maritime_vhf_corpus_full.xlsx`** before
   going into Article I. The MVP's `F1_PCT` table still shows V4.2 at 26.4 —
   deliberately left stale rather than mixed with subset figures, and flagged
   in-code.

### Also noticed, not acted on

- **`mm_intention` contributes zero signal.** Expected=0 with zero
  Expected≠Observed mismatches on all 294 annotated turns — it can neither
  reward nor penalise any rule. V2.7's score comes entirely from
  `modal_verbs`. Noted in `corpus_mapping.py`; the WP4.4 mapping may need
  revisiting.
- **V5.3 is unscorable on this corpus** — `spelling_digits` has **0**
  annotated turns in the 397-turn subset (it had 9 FP / 0 TP on the full
  corpus). It was left untouched rather than blind-edited, since there is no
  local signal to verify a change against. Fix it in the same pass that gets
  the full corpus.
- **V1.1's headline F1 is degenerate on this subset.** All 294 annotated turns
  are gold violations for `identify_calling_station`, so a rule that always
  predicted "violation" would score ≈1.0 here. On the full corpus it is
  ~1,420/2,238, so this is a subset artefact — but worth knowing before
  quoting the 397-turn number anywhere.
- **New:** `smcp_analysis/test_checker_rules.py` — 9 regression tests locking
  in the polarity and lexicon scope of both corrected rules. Runs with pytest
  or standalone (`python3 smcp_analysis/test_checker_rules.py`). These are the
  project's first tests; the defects fixed this session were both invisible to
  a running app and only surfaced by scoring against gold.
