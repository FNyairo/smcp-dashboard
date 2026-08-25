# SMCP Dashboard — Increment Plan: Exchange-Level Layer → Dual-Standard Rulebook

**Prepared for:** Franklin Nyairo
**Date:** 2026-08-25
**Relationship to existing docs:** scopes backlog item **B8** (exchange-level analysis) out of `SMCP_Dashboard_TwoIncrement_Plan.md` into an executable increment, and adds a second increment for the SMCP/IALA dual-standard question that B8 must land before. Does not supersede the Two-Increment Plan — this is Increment 1 engine items 2–3 made concrete, plus one item that plan does not currently contain. `Variable_Coverage_Tracker.md` remains the canonical variable list.

---

## 1. Verified starting point (2026-08-25)

Everything below was checked against the code, not inferred from the docs.

**The engine is per-turn, and says so.** `smcp_analysis/checker.py`, `analyse_utterances()` docstring: *"All 11 rules judge a single turn's text in isolation."* Confirmed by execution — three probes:

| Probe | Input | Result |
|---|---|---|
| Verbatim repetition | Two identical consecutive turns | Both scored identically. No comparison performed. |
| Wrong readback | `INSTRUCTION. Alter course to one eight zero.` → `ANSWER. I am altering course to zero eight one.` | Transposed heading **not detected**. Both turns flagged for V1.1 (missing `THIS IS`) instead. |
| Obligation vs. recommendation | `You are required to proceed…` vs. `You need to proceed…` | **Identical output, zero violations.** Neither string is in V2.7's modal lexicon. |

The readback probe is the one that matters operationally: a transposed heading is the classic VHF failure mechanism, and the current engine scores it as a clean exchange.

**Partial context plumbing already exists but is unfed.**
- `analyse_utterances()` detects an exchange-id column (`exchange_id`, `exchangeid`, `exchange_no`, `exchange_number`, `scenario_id`, `conversation_id`) and maintains `position` per exchange.
- `_CONTACT_ESTABLISHED_AFTER = 2` and `_identification_check()` consume `ctx["position"]` — the **only** rule that reads context today, added 2026-08-25.
- The code states the limitation plainly: with no exchange-id column *"the whole upload counts as ONE exchange"*, so second and subsequent exchange openings are under-flagged.

**No caller emits exchange identity.** `mvp/app.py:369` calls `analyse_utterances(rows)` bare. `dashboard/app.py` passes `score_speakers` and `identification_standard` but no exchange id.

**The eval harnesses cannot evaluate exchange-level rules at all.** All three (`eval_harness.py:53`, `eval_harness_holdout.py:90`, `eval_harness_real.py:28`) call `analyse_utterances()` with **a single-turn list per call**. Any cross-turn rule scores identically to a no-op under the current harness. This is a hard blocker, not a detail — see Stage 0.

**A dual-standard toggle already exists, for one rule.** `dashboard/app.py:2330` — `st.radio("Identification standard (V1.1)", ["corpus", "procedural"])`, threaded at lines 2365 / 2419, persisted onto the session at 2382 / 2464. The pattern to generalise is already shipped and already carries the right warning: *"Results from the two are not comparable."*

**The standards conflict is real and unresolved.** `WP4.4 Activity guidelines FINAL.docx.md` — the canonical 36-variable reference — contains **zero occurrences of "SMCP"** and describes its themes as *"Standard IALA message function markers"* and *"IALA-based requirements"*. The code is SMCP-branded throughout. `Variable_Coverage_Tracker.md` already records one downstream symptom: the corpus codes eight message markers including INTENTION, WP4.4's Theme 2 lists seven.

---

## 2. Sequencing decision: exchange layer first

Confirmed with Franklin 2026-08-25.

The usual argument for B8 is variable count — one structural change unlocks ~6 canonical variables (V1.2, Over #3, Out #4, read-back #23–24, completeness #36) versus one variable per additional regex.

The stronger argument is that **it gates the standards work**. Most of what actually separates SMCP from IALA VTS phraseology is exchange-level:

- whether identification is required on continuation turns (the live `corpus`/`procedural` disagreement)
- whether an instruction must be read back, and by whom
- Over/Out placement, which is defined by turn handover
- completeness, which the corpus already evaluates per-exchange, not per-turn

Build the toggle first and it would be switching between two standards the engine is structurally unable to tell apart. **E1 before E2 is not a preference; E2 is mostly inexpressible without E1.**

---

## Increment E1 — Exchange-level context layer (≈2–3 weeks)

**Goal:** the engine can see an exchange, not just a turn, and the first cross-turn rule is measured on held-out data.

**Relationship to B9 (graph refactor):** B9 is not a hard prerequisite, but cross-turn checks are the one place in this system with a **genuine data dependency** — they consume turn-level outputs. Under the graph architecture that is declared as an edge; in the current per-turn loop it has to be a second pass with an implicit ordering contract. If B9 is going to happen, doing it before E1 avoids building that contract twice. If B9 slips, E1 can still proceed as a second pass — but write the pass as a separate module (`smcp_analysis/exchange.py`), never as more branches inside the per-turn loop, so it ports to a node cleanly.

### Stage 0 — Make exchange-level rules *measurable* (do this first)

Non-negotiable. Today's harnesses feed one turn per call, so a cross-turn rule would score 0/0 and look harmless.

1. Add `eval_harness_exchange.py` that feeds **whole exchanges** to `analyse_utterances()` and scores exchange-level detections.
2. Confirm the existing per-turn numbers are unchanged when the same corpus is fed exchange-wise rather than turn-wise. Any drift here is a bug in the new path, not a finding.
3. Decide and record the unit of evaluation: per-exchange, or per-turn-within-exchange. They give different denominators and the two are not interchangeable — the same mistake the Variable Coverage Tracker already flags for full-corpus vs. subset F1 figures.

**Acceptance:** the 11 existing rules produce byte-identical detections under both harnesses.

### Stage 1 — Thread exchange identity through every caller

4. Emit `exchange_id` from: typed entry, CSV/Excel/DOCX upload, Practice Mode scenarios, and all eval harnesses. Practice Mode is the easy win — its scenarios already have boundaries (`scenarios/` has five scenario families on disk).
5. For uploads with no exchange column, **ask rather than guess.** A UI field ("does this file contain one exchange or several?") is honest; inferring boundaries from content is not — see §5.
6. `mvp/app.py:369` needs the same treatment or the MVP silently diverges from the dashboard.

**Acceptance:** every code path that calls `analyse_utterances()` supplies an exchange id or an explicit declaration that the upload is a single exchange. Recorded on the session.

### Stage 2 — First cross-turn rule: readback verification

Start narrow. **Numerics only.**

7. Extract structured values from an instruction/advice turn: course/heading, speed, VHF channel, position, ETA, anchorage number.
8. Compare against the responding turn's extracted values.
9. Emit three distinguishable outcomes — `readback_correct`, `readback_mismatch`, `readback_absent` — not a single boolean. A missing readback and a wrong readback are different failures with different risk tiers, and collapsing them repeats the V2.5 mistake of one rule standing in for six variables.
10. Set risk tier deliberately: a numeric mismatch on a course or channel is arguably the most operationally severe detection in the whole engine, and should route through the Critical branch (`SMCP_Dashboard_TwoIncrement_Plan.md`, Increment 2 item 3b) rather than being averaged into a session percentage.

**Acceptance:** the `one eight zero` → `zero eight one` probe above is detected as `readback_mismatch`, and precision/recall are reported on data not used to build the extractor.

### Stage 3 — The variables E1 unblocks

Once exchange position and pairing exist, in rough order of tractability:

11. **V1.2 addressee** — currently F1 0.005 because its `only_if` guard requires a literal `THIS IS` before it evaluates anything. Needs "is this the opening turn?", which Stage 1 provides. Target ≥ 0.7.
12. **Over (#3) / Out (#4)** — presence of `OVER` where a handover is expected, `OUT` at exchange close. Both are defined relative to position in the exchange; neither is checkable per-turn. Note V5.1 does **not** cover these — it only fires on the joint phrase `OVER AND OUT`.
13. **Completeness (#36)** — the corpus already codes this per-exchange, so it is structurally in scope for the first time.

**E1 done when:** exchange identity flows end to end; readback verification is implemented, tiered, and measured on held-out data; V1.2 is re-measured against a real target rather than parked at 0.005.

---

## Increment E2 — Dual-standard rulebook profile (≈1–1.5 weeks, after E1)

**Goal:** SMCP and IALA are both selectable, the difference between them is explicit and auditable, and results from the two can never be silently mixed.

### Design

14. **One profile parameter, not a boolean per rule.** `analyse_utterances(..., standard="smcp" | "iala" | "corpus")`. Per-rule switches will not survive 36 variables. Deprecate `identification_standard` into it, keeping the current default so published F1 keeps describing shipped behaviour.
15. **Config, not code.** Extend the `smcp_analysis/config/variable_methods.yaml` already specified in `README_GRAPH.md` §3 with a standard axis. Each variable declares, per standard: applicable (yes/no/n-a), pattern or template set, risk tier, expected phrasing shown to the learner. The mapping stays a reviewable research artefact rather than buried in branches.
16. **Audit which variables actually diverge — expect fewer than ten.** Contractions, modals, politeness, digit-by-digit are identical under both standards and must not be duplicated. Expected divergence set, to be confirmed against source texts rather than assumed: identification on continuation turns; readback expectations; `RECEIVED` vs `ROGER`; Over/Out; the marker inventory (SMCP's eight incl. INTENTION vs. WP4.4's seven). **This audit is the deliverable of E2's first day** and is itself a thesis-worthy artefact — a documented, clause-level comparison of the two standards as applied to one corpus.
17. **Enforce non-comparability, don't just warn about it.** The standard is already stamped on the session (`dashboard/app.py:2382`). Add: the session-trend chart refuses to plot sessions recorded under different standards rather than averaging them, and every exported report names the governing standard in its header.

### Selection policy

18. The standard is **declared, never detected.** Bind it to scenario/exercise metadata that the instructor sets — not inferred from transcript content.

This is not conservatism. `checker.py`'s own V1.1 commentary records that the 2026-07 "continuation opener" heuristic — inferring exchange role from wording — was tested and **rejected**, costing 33 true positives for zero false-positive gain, and that content-guessing is what produced the over-flagging it was meant to fix. Same failure mode, same answer.

**E2 done when:** an instructor selects the governing standard per exercise; the divergence audit exists as a document; the two standards produce different, individually-defensible outputs on the same transcript; and no chart or export can mix them.

---

## 3. The honest bottleneck: no gold labels for readback correctness

State this plainly in the write-up rather than discovering it at evaluation time.

The annotated corpus codes the **presence** of prowords. It does not code whether a readback **matched** the instruction it was answering. So:

- Stage 2 has no gold standard to measure against on delivery.
- A new annotation pass is required — instruction/response pairs labelled correct / mismatch / absent.
- This is the real critical path on E1, not the code.

Two mitigations, neither free:
- **Synthetic evaluation set.** Author paired transcripts with deliberately injected mismatches. Fast, fully controlled, and honest about what it is — it measures whether the extractor works, **not** whether readback errors occur at realistic rates in operational speech. Do not report synthetic figures as corpus figures.
- **Targeted annotation.** Label readback pairs only, on a subset. Slower, but the only route to a citable number.

Related caveat already on file and still applicable: `eval_harness_holdout.py`'s split is not a true blind test, since the rules were tuned by inspecting the same corpus (see backlog B4).

---

## 4. Risks and explicit non-goals

| Risk | Mitigation |
|---|---|
| Exchange boundaries guessed from content | Declared, never inferred (§18). Ask the uploader. |
| Cross-turn logic grafted into the per-turn loop | New module `smcp_analysis/exchange.py`; ports to a graph node cleanly. |
| Readback rule ships unmeasured because harnesses feed single turns | Stage 0 gates Stage 2. |
| New numbers cited alongside old ones | Exchange-level F1 has a different denominator. Never mix with per-turn figures — the same discipline the Variable Coverage Tracker already applies to full-corpus vs. subset numbers. |
| Standards toggle used to make weak rules look better | The audit (§16) fixes what each standard requires *before* any rule is re-tuned. |

**Non-goals for E1/E2:** the SentenceTransformer semantic layer (Theme 3 — fully worded questions/answers, S+V+O); audio/ASR; splitting V2.5 into six distinct marker rules. The V2.5 split is deliberately deferred to after E1 — obligation-vs-recommendation (`INSTRUCTION` vs `ADVICE`) is far more meaningful once instruction/response pairs are visible, and doing it now would mean doing it twice.

---

## 5. Backlog rows to update in `SMCP_Dashboard_TwoIncrement_Plan.md`

| # | Item | New status |
|---|---|---|
| B8 | Exchange-level analysis | **Scoped and prioritised (2026-08-25)** — see this file. Confirmed as the next engineering pass ahead of the semantic layer. |
| B10 | *(new)* Exchange-aware eval harness | **Not started — gates B8 Stage 2.** All three current harnesses feed one turn per call, so cross-turn rules are structurally unmeasurable today. |
| B11 | *(new)* SMCP/IALA divergence audit + dual-standard rulebook profile | **Not started — depends on B8.** Generalises the shipped V1.1 `corpus`/`procedural` toggle (`dashboard/app.py:2330`) to a profile over all 36 variables. |
| B12 | *(new)* Readback-pair annotation pass | **Not started — critical path for B8 Stage 2.** The corpus codes proword presence, not readback correctness. No gold labels exist for the rule E1 is built to add. |

---

## 6. Open questions for the supervisor / DigiMar partners

1. **Which standard governs when SMCP and IALA disagree** — or is dual-standard selection itself the research contribution? (Current working answer: both, selectable, with the divergence documented.)
2. **Is a readback-pair annotation pass fundable within the thesis timeline**, or should Stage 2 ship with synthetic evaluation and an explicit limitation?
3. **Unit of evaluation for exchange-level variables** — per-exchange or per-turn-within-exchange? This determines whether the new figures can sit in the same table as the existing ones. (They cannot sit in the same table under different denominators.)
4. **Does WP4.4 intend Theme 1's "(5)"** to include a fifth item that was never listed? The header/list mismatch is still open (Variable Coverage Tracker, Known Issues #1) and affects the denominator of any coverage claim.
