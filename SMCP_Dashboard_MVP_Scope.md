# SMCP Dashboard — MVP Scope Definition (v1)

**Prepared for:** Franklin Nyairo
**Date:** July 2026
**Relationship to existing docs:** narrows the "full thesis build" scope in `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` down to the smallest slice worth testing first. Nothing below is cancelled — it's deferred until the MVP answers its one question.

---

## The one hypothesis this MVP tests

Rule-based detection, on a small, deliberately bounded set of SMCP variables, produces precision/recall numbers defensible enough to report — measured against the real 2,238-turn annotated corpus you already have (`maritime_vhf_corpus.xlsx`, `eval_harness_real.py`).

Everything else (full 36-variable coverage per the WP4.4 risk matrix, semantic layer, audio input, persistence, auth, exports, expert validation, hosting) is downstream of this and does not need to exist yet.

---

## MVP variable set — chosen from numbers you already measured

**Core (ship as-is — this is the MVP):**

| Rule | Check | Precision | Recall | F1 |
|---|---|---|---|---|
| V1.1 | Calling station identification | 0.993 | 0.998 | **0.995** |
| V4.3 | No contracted forms | 1.0 | 0.945 | **0.972** |
| V2.1 | QUESTION marker present | 0.723 | 0.872 | **0.791** |

**Borderline (include, report honestly, don't polish further yet):**
**Wired into `mvp/app.py`'s `MVP_RULE_IDS` as of 2026-07-11** (HANDOVER.md §5
item 2) — no new engineering was needed, both rules were already implemented
and evaluated. MVP is now 5 rules, not 3.

| Rule | Check | F1 |
|---|---|---|
| V4.2 | No colloquial expressions | 0.264 |
| V3.1 | Transmission ≤ 40 words | 0.226 |

**Explicitly parked, not MVP** (near-zero on real data, or structurally blocked — revisit only after the above is locked and written up):
- **V1.2** (F1 0.005) — needs exchange-position context (is this the opening turn?), a real engineering item, not a regex fix.
- **V2.5** (F1 0.346, precision 0.216) — the "declarative instruction" broadening helped recall but precision is still weak.
- **V2.7** (F1 0.106), **V5.2 / V5.3** (≈0) — too weak or too rare in this corpus to report yet.
- The **18 of the 36 WP4.4 risk aspects with no automatic rule at all** (SVO structure, most prowords, phonetic alphabet, tone/pace/clarity, completeness-of-communication, local-language use — see `Variable_Coverage_Tracker.md` for the full breakdown against the canonical 36) — these need semantic matching, audio, or exchange-level analysis. Out of scope until the rule-only MVP is validated.

---

## What ships in the MVP

1. **Input:** typed/pasted transcript or CSV upload (CSV upload added 2026-07-11, HANDOVER.md §5 item 3). No audio, no mic, no ASR.
2. **Engine:** exactly the 5 rules above (3 core + 2 borderline, both tiers now wired in). Nothing added, nothing "fixed" pre-emptively — the goal is to report what you honestly have, not chase F1 improvements before the scope is confirmed.
3. **Output:** the existing eval harness re-run against the annotated corpus, producing the same TP/FP/FN/precision/recall/F1 table already in `eval_results_real.csv`. **That table is the deliverable** — not a polished dashboard page.
4. **Storage:** none needed. CSV in, CSV out.
5. **Explicitly out:** auth/RBAC, GDPR pipeline, database persistence, exports, recommendation engine, expert validation UI, VPS hosting migration.

---

## Success criteria (confirm with your supervisor)

MVP is "done" when you can show, on held-out annotated data:
- At least 3 variables at F1 ≥ 0.75 (you already have this — V1.1, V4.3, and close on V2.1).
- A written rationale for every variable **not** in the MVP set (you already have this in the code comments in `smcp_checker.py` / `corpus_mapping.py` — it just needs collecting into a short writeup).
- A repeatable eval run that reproduces the same numbers each time.

---

## Immediate next 3 steps

1. **Freeze the rule set** to the 3–5 above. Stop iterating on V1.2 / V2.5 / V2.7 / V5.2 / V5.3 for now — they're documented; that's enough for this phase.
2. **Hold out ~20% of the annotated corpus** you haven't tuned against, re-run `eval_harness_real.py` on just that slice, and confirm the numbers roughly match the full-corpus figures above. This is the first real "test" of the MVP.
3. **Write a one-page note** (variable set + rationale for inclusion/exclusion) for your supervisor before building anything further — the cheapest possible check that this is the right thing to scope down to.

---

## What this defers from the full Action Plan

All of Phase 1 (refactor, Postgres, auth, GDPR), Phase 3 (audio/mic input), Phase 4 (risk mapping, export, expert validation), Phase 5 (VPS hosting), and the SentenceTransformer semantic layer in Phase 2. None of it is wasted work — it's just not required to answer the one question this MVP exists to answer.
