# Maritime VHF Corpus Taxonomy -> smcp_checker.py Rule Mapping

39 real annotated variables found in `maritime_vhf_corpus_full.xlsx` (identical set across all 8 scenario tabs). 19 map to one of the engine's 11 implemented rules; 20 have no automatic check today.

**Relationship to the canonical reference:** as of 2026-07-11, `WP4.4 Activity guidelines FINAL.docx.md` (Annex 7.1) is the project's single main-reference variable list — **36 risk aspects** across 7 themes. This 39-item corpus taxonomy is not that list; it's the raw WP4.3 human-coder annotation codebook that WP4.4's 36-item matrix was distilled from (most rows map 1:1 by name; 3 corpus codes were dropped/merged in the WP4.4 consolidation — see `dashboard/corpus_mapping.py` docstring). Do not "correct" the 39 here to 36 — it reflects the real column count in the annotated Excel corpus. For the full 36-item canonical list mapped to rules and MVP/dashboard status, see `Variable_Coverage_Tracker.md`.

| # | Corpus variable | Sub-type | Maps to | Note |
|---|---|---|---|---|
| 1 | STATE ADDRESSEE |  | V1.2 | Direct match. smcp_checker._has_addressee checks for >=1 word before 'THIS IS'. |
| 2 | IDENTIFY CALLING STATION | (This is) | V1.1 | Direct match. smcp_checker._has_identification looks for 'THIS IS' / emergency openers. |
| 3 | IDENTIFY (NAME) | (station's name) | *unmapped* | No automatic check exists for verifying the *correct* station name was used (only that 'THIS IS' is present, via V1.1). Would need named-entity matching against the anonymised vessel/station tokens. Currently unimplemented. |
| 4 | USE OF OVER |  | *unmapped* | NOT the same check as V5.1. V5.1 only fires on the specific bad phrase 'OVER AND OUT'; it says nothing about whether OVER was used/omitted when it should have been. Flagged as unmapped to avoid an inflated/incorrect P/R number. |
| 5 | MESSAGE MARKERS | QUESTION | V2.1 | Direct match. |
| 6 | MESSAGE MARKERS | ANSWER | V2.5 | V2.5 regex includes \bANSWER\b. |
| 7 | MESSAGE MARKERS | INTENTION | V2.7 | Direct match (_has_intent_marker). |
| 8 | MESSAGE MARKERS | INSTRUCTION | V2.5 | V2.5 regex includes \bINSTRUCTION\b. |
| 9 | MESSAGE MARKERS | ADVICE | V2.5 | BUG FOUND: V2.5's regex checks for the word 'ADVISE' (verb), not 'ADVICE' (the actual SMCP message marker, a noun). As written the rule can never match this corpus variable. Mapped here for completeness but effectively non-functional until the regex is fixed. |
| 10 | MESSAGE MARKERS | INFORMATION | V2.5 | V2.5 regex includes \bINFORMATION\b. |
| 11 | MESSAGE MARKERS | REQUEST | V2.5 | V2.5 regex includes \bREQUEST\b. |
| 12 | MESSAGE MARKERS | WARNING | V2.5 | V2.5 regex includes \bWARNING\b. |
| 13 | FULLY WORDED QUESTIONS | (what, where, why, how, etc) | *unmapped* | Requires grammatical/semantic judgement of sentence completeness. Not automatable with regex. |
| 14 | SPELLING OUT DIGITS SEPARATELY | (position, bearing, time, course, etc) | V5.3 | Complementary/inverse framing: Excel marks correct digit-by-digit usage as Observed=1; V5.3 flags compound number words (ten, twenty, hundred, ...) as violations. Both target the same SMCP rule from opposite directions -- treated as equivalent for evaluation purposes. |
| 15 | FULLY WORDED ANSWER | (to yes/no question) | *unmapped* | Requires grammatical judgement. Not automatable with regex. |
| 16 | FULLY WORDED REPETITION | (instruction - message markers used or not) | *unmapped* | Requires grammatical judgement. Not automatable with regex. |
| 17 | FULLY WORDED REPETITION | (advice - message markers used or not) | *unmapped* | Requires grammatical judgement. Not automatable with regex. |
| 18 | USE OF S+V+O/AD STRUCTURE | subject + verb + object/adverb structure | *unmapped* | Requires syntactic parsing (POS tagging / dependency parse). Not implemented; candidate for the planned SentenceTransformer/semantic layer, not regex. |
| 19 | SIMPLE SENTENCE | (one piece of information per sentence) | V3.1 | Approximate proxy only: V3.1 is a word-count (<=40 words) ceiling, not a check for single-idea-per-sentence. Likely to under- or over-fire relative to the real variable. |
| 20 | USE OF MODAL VERBS | may, might, could, should, have to | V2.7 | V2.7's _has_intent_marker regex does not actually check modal verbs (may/might/could/should/have to) -- it checks INTEND TO/WILL/AM/PROCEEDING. Mapped per the checker's own docstring but the regex does not match the corpus variable's literal definition. Likely a source of false negatives. |
| 21 | USE OF ABBREVIATED FORMS | WON'T | V4.3 | Direct match (_no_contractions covers won't). |
| 22 | USE OF ABBREVIATED FORMS | other ('ll, 're) | V4.3 | Direct match (_no_contractions covers 'll/'re and other contractions). |
| 23 | USE OF PROWORDS | Repeat | *unmapped* | No rule checks for appropriate use of the 'Repeat' proword itself (only its misuse as a retransmission request, via V5.2 -- a different corpus variable, see proword_say_again). |
| 24 | USE OF PROWORDS | Say again | V5.2 | Direct match (_say_again_not_repeat). |
| 25 | USE OF PROWORDS | Read back | *unmapped* | Not implemented. |
| 26 | USE OF PROWORDS | Received | *unmapped* | Not implemented. |
| 27 | USE OF PROWORDS | Spell | *unmapped* | Not implemented. |
| 28 | USE OF PROWORDS | Stand by | *unmapped* | Not implemented. |
| 29 | USE OF PROWORDS | Understood | *unmapped* | Not implemented. |
| 30 | USE OF PROWORDS | Copy (that) | V4.2 | 'Copy that' is not an official SMCP proword; V4.2 flags it as colloquial/non-standard, which is the same judgement the corpus is recording. Direction matches. |
| 31 | USE OF PROWORDS | Roger (that) | V4.2 | Same reasoning as Copy (that) -- 'Roger that' is non-standard; V4.2 flags it. Direction matches. |
| 32 | USE OF MARINE ALPHABET |  | *unmapped* | Declared in smcp_data/variables.py as V6.2 but never implemented as a check in smcp_checker.py's 11-rule inventory. |
| 33 | FORMAL TONE OF COMMUNICATION APPROPRIATE |  | *unmapped* | Manual assessment only, per checker docstring. |
| 34 | PACE OF SPEAKING APPROPRIATE |  | *unmapped* | Requires audio; manual assessment only. No ASR/audio pipeline exists yet. |
| 35 | CLARITY OF SPEECH APPROPRIATE |  | *unmapped* | Requires audio; manual assessment only. |
| 36 | USE OF LOCAL LANGUAGE | when unsuitable | *unmapped* | Would need language-ID on the transcript. Not implemented. |
| 37 | FORMS OF POLITENESS |  | V4.2 | Partial match only: V4.2's regex does not check 'please'/'thank you' at all (per its own docstring) -- it only catches the ok/yeah/roger-that colloquial family, which happens to overlap with 2 of the 9 'USE OF PROWORDS' sub-variables above, not with this variable's 'please/thank you' scope. Mapped loosely; expect weak recall on this variable specifically. |
| 38 | COMPLETENESS OF COMMUNICATION |  | *unmapped* | Evaluated at the whole-exchange level in the corpus (explicitly stated in GENERAL sheet guideline #16), not per-turn. The current engine only ever looks at one utterance at a time, so this variable is structurally out of scope until exchange-level analysis exists. |
| 39 | USE OF OUT |  | *unmapped* | Same caveat as USE OF OVER: V5.1 only fires on the joint phrase 'OVER AND OUT', not on presence/absence of OUT on its own. Flagged as unmapped. |

## Rules and the corpus variables that feed them
- **V1.1**: identify_calling_station
- **V1.2**: state_addressee
- **V2.1**: mm_question
- **V2.5**: mm_answer, mm_instruction, mm_advice, mm_information, mm_request, mm_warning
- **V2.7**: mm_intention, modal_verbs
- **V3.1**: simple_sentence
- **V4.2**: proword_copy_that, proword_roger_that, forms_of_politeness
- **V4.3**: abbrev_wont, abbrev_other
- **V5.2**: proword_say_again
- **V5.3**: spelling_digits

## First honest run against the real corpus (2,238 VTS turns, all 8 scenarios)

Only 10 of the 11 automatic rules have a corpus correspondent (V5.1 has none -- see
"USE OF OVER" / "USE OF OUT" above). Scored with `eval_harness_real.py`:

| Rule | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| V1.1 | 1417 | 808 | 3 | 0.64 | 1.00 | 0.78 |
| V1.2 | 1 | 0 | 378 | 1.00 | 0.00 | 0.01 |
| V2.1 | 34 | 13 | 5 | 0.72 | 0.87 | 0.79 |
| V2.5 | 4 | 46 | 212 | 0.08 | 0.02 | 0.03 |
| V2.7 | 2 | 18 | 169 | 0.10 | 0.01 | 0.02 |
| V3.1 | 12 | 18 | 64 | 0.40 | 0.16 | 0.23 |
| V4.2 | 94 | 44 | 481 | 0.68 | 0.16 | 0.26 |
| V4.3 | 103 | 0 | 6 | 1.00 | 0.94 | 0.97 |
| V5.2 | 0 | 2 | 0 | 0.00 | 0.00 | 0.00 |
| V5.3 | 0 | 9 | 0 | 0.00 | 0.00 | 0.00 |
| **MICRO** | 1667 | 958 | 1318 | **0.64** | **0.56** | **0.59** |

Compare to the 19-utterance synthetic seed set in `eval_harness.py`: micro P 0.69 / R 0.87 / F1 0.77.
Real transcripts are meaningfully harder than hand-typed test sentences (F1 0.59 vs 0.77), and the
per-rule breakdown shows *why*:

- **V4.3 (contractions)** is genuinely strong (F1 0.97) -- a plain regex check on real text.
- **V1.1 (identification)** has near-perfect recall but poor precision (808 false positives): the
  rule fires on *every* turn lacking a literal "THIS IS"/all-caps opener, but the corpus only expects
  identification at specific exchange-opening moves, not on every turn. Needs a move-aware `only_if` guard.
- **V1.2 (state addressee)** is almost dead (recall 0.00, 378 missed): its `only_if` guard requires
  "THIS IS" to already be present before it even evaluates -- on real transcripts most turns never
  contain that literal string, so the rule almost never runs.
- **V2.5 / V2.7 (message markers, intention)** are effectively non-functional on real data (F1 0.02-0.03):
  their `only_if` guards look for punctuation/lexical cues (question marks, "going to", "plan to") that
  real radio speech rarely contains even when a marker *should* have been used -- so the rule never
  gets a chance to fire on most real violations.
- **V4.2 (colloquial/politeness)** has low recall (0.16, 481 missed): it only catches a handful of slang
  words; the "forms of politeness" corpus variable is mapped loosely here (see note above) and is likely
  driving most of the misses.
- **V5.2 / V5.3** are essentially untested by this corpus (near-zero support) -- too rare in real
  transcripts to draw conclusions.

**Bottom line:** the engine's real-world recall (0.56) is well below what the synthetic 19-example
harness suggested (0.87). The dominant failure mode is `only_if` applicability guards written for
clean, textbook SMCP phrasing that rarely appears verbatim in messy real transcripts -- not the core
regex logic itself, which mostly works when it gets a chance to run (see V4.3, V2.1).

## Second run — after Phase 1 fixes (2026-07)

Same corpus, same harness, run after three targeted fixes to `smcp_checker.py`. Full results in
`eval_results_real_after_fix.csv`.

| Rule | TP | FP | FN | Precision | Recall | F1 | vs. before |
|---|---|---|---|---|---|---|---|
| V1.1 | 1417 | 10 | 3 | 0.99 | 1.00 | **1.00** | F1 0.78 -> 1.00 |
| V1.2 | 1 | 0 | 378 | 1.00 | 0.00 | 0.01 | unchanged (documented limitation, not attempted) |
| V2.1 | 34 | 13 | 5 | 0.72 | 0.87 | 0.79 | unchanged |
| V2.5 | 187 | 677 | 29 | 0.22 | 0.87 | **0.35** | F1 0.03 -> 0.35 |
| V2.7 | 54 | 793 | 117 | 0.06 | 0.32 | **0.11** | F1 0.02 -> 0.11 |
| V3.1 | 12 | 18 | 64 | 0.40 | 0.16 | 0.23 | unchanged |
| V4.2 | 94 | 44 | 481 | 0.68 | 0.16 | 0.26 | unchanged |
| V4.3 | 103 | 0 | 6 | 1.00 | 0.94 | 0.97 | unchanged |
| V5.2 | 0 | 2 | 0 | 0.00 | 0.00 | 0.00 | unchanged |
| V5.3 | 0 | 9 | 0 | 0.00 | 0.00 | 0.00 | unchanged |
| **MICRO** | 1902 | 1566 | 1083 | **0.55** | **0.64** | **0.59** | F1 flat; composition shifted (see below) |
| Utterance-level exact match | -- | -- | -- | -- | -- | **52.9%** | up from 26.1% |

**What actually changed, and why:**

- **V1.1 is effectively solved.** The original "continuation opener" fix idea (exempt short replies
  starting with YES/ROGER/OK...) was tried first and **rejected** -- verified against the gold labels,
  it had zero effect on the 808 false positives and converted 33 real true positives into false
  negatives (net worse, F1 0.78 -> 0.77). Inspecting the actual false-positive texts instead showed
  797 of 808 (98.6%) were bare anonymised placeholder tokens -- literally the strings `"VTS"`,
  `"PILOT"`, `"VESSEL"`, `"VTS/PILOT"` -- used by this corpus as a minimal station self-identification,
  which the original regex couldn't recognise because it requires a trailing word after an all-caps
  token. Adding a dedicated bare-identifier pattern fixed 798 of the 808 false positives at zero
  recall cost.
- **V2.5 and V2.7's regex fixes (ADVICE noun, modal verbs) had *zero* measurable effect on their own.**
  Verified: 212/216 (98%) of real V2.5 gold violations and 157/171 (92%) of real V2.7 gold violations
  never reached the check function at all, because the `only_if` applicability guard only fired on
  narrow trigger phrases (question marks, "can you", "going to", "plan to") that real declarative VTS
  instructions ("Please call me back...", "Proceed and...", "Pilotage confirmed...") essentially never
  contain. Broadening both guards to "any substantive transmission (>4 words)" let the already-correct
  regex actually run, producing the F1 gains above. This is a real but partial fix: precision drops
  (0.08->0.22 for V2.5, 0.10->0.06 for V2.7) because word-count alone can't fully distinguish
  "this needs a marker" from "this doesn't" -- the same class of limitation as V1.2 below.
- **V1.2 remains an open, documented limitation, not attempted.** Its guard requires the literal
  string "THIS IS" before it evaluates anything; recall is 0.00 because most real violations skip the
  calling convention entirely. A broader lexical regex was tried informally and rejected as overfitting
  to this corpus's own anonymisation convention. The real fix needs the engine to know whether an
  utterance is the *opening* turn of an exchange -- exchange-position context that `analyse_utterances()`
  does not currently track for arbitrary input. Scoped as a follow-up, not part of this pass.
- **Micro-F1 stayed flat (0.59) despite real per-rule gains** because V2.5/V2.7 now fire on roughly
  850-900 turns each (vs. ~20-50 before), pulling precision down at scale even as recall and per-rule
  correctness improved. The more trustworthy single number for "did this pass make the engine better"
  is the **utterance-level exact-match rate, which nearly doubled (26.1% -> 52.9%)** -- more transcript
  turns now get *all* scored rules right simultaneously, which is the metric that matters for a student
  trusting the dashboard's turn-by-turn feedback.
- **V3.1, V4.2, V5.2, V5.3 were not touched in this pass** -- out of scope for the specific bugs found
  during corpus mapping; still candidates for a future iteration.
