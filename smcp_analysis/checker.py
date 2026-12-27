"""
smcp_checker.py — Rule-based SMCP compliance engine

Checks each utterance against SMCP variables across 7 themes.
Returns structured violation records compatible with the dashboard's
Transcript Viewer and Compliance Analysis pages.

Scoring scope: by default every turn is scored. analyse_utterances() also
accepts score_speakers={"VTS"} to grade one side of a dialogue only — used for
scripted practice scenarios, where the VESSEL side is a fixed correct prompt
and scoring it measures the script rather than the operator. Excluded turns are
still returned as context but leave every denominator untouched. See the
analyse_utterances() docstring; the contract is pinned by
smcp_analysis/test_speaker_filter.py.

Rule inventory (11 automatic rules):
  V1.1  Calling station identification (THIS IS / distress opener)
  V1.2  Addressee stated before THIS IS
  V2.1  QUESTION marker present when asking a question
  V2.5  REQUEST / ADVISE / CONFIRM present in request transmissions
  V2.7  Modal verbs (may/might/could/should/will/…) avoided
  V3.1  Transmission length ≤ 40 words
  V4.2  No colloquial / unrecommended expressions
  V4.3  No contracted forms (won't, I'll, they're, etc.)
  V5.1  OVER and OUT not used together
  V5.2  SAY AGAIN used instead of REPEAT for retransmission requests
  V5.3  Compound number words avoided; digit-by-digit pronunciation used

Alignment with Excel observation checklist
──────────────────────────────────────────
Excel observation              → Rule in this checker
STATE ADDRESSEE                → V1.2
IDENTIFY CALLING STATION       → V1.1
USE OF OVER / USE OF OUT       → V5.1
MESSAGE MARKERS (question)     → V2.1
MESSAGE MARKERS (request,      → V2.5
  advice, information, etc.)
USE OF MODAL VERBS             → V2.7 (discouraged: flagged when PRESENT.
                                  The co-mapped MESSAGE MARKERS: INTENTION
                                  variable has zero violations anywhere in
                                  the annotated corpus, so it contributes no
                                  signal — see the V2.7 note below.)
SPELLING OUT DIGITS SEPARATELY → V5.3 (complementary: Excel detects
  (zero, one, two … nine)         correct digit words as positive;
                                  V5.3 flags compound words as wrong —
                                  both sides of the same coin, no conflict)
USE OF ABBREVIATED FORMS       → V4.3
USE OF PROWORDS (say again)    → V5.2
FORMS OF POLITENESS            → V4.2 (2026-07-27: politeness forms are now
  (please, thank you, ok, yeah)   flagged, not treated as advisory — the
                                  corpus codes them Expected=0, and they are
                                  98.7% of V4.2's gold signal. See V4.2 note.)
SIMPLE SENTENCE structure      → V3.1 (automatic proxy: word-count limit)

Features requiring MANUAL assessment (not auto-checkable):
  8–11: Fully worded answer / repetition; S+V+O/AD structure; simple sentence
  16–19: Formal tone; pace; clarity; use of local language
  21: Completeness of communication
"""

import re

# ═════════════════════════════════════════════════════════════════════════════
# CHECK FUNCTIONS  (True = compliant, False = violation)
# ═════════════════════════════════════════════════════════════════════════════

# ── V1.1 ─────────────────────────────────────────────────────────────────────
# 2026-07 fix, v1: honest-eval run against the real 2,238-turn annotated VHF
# training corpus (see dashboard/eval_results_real.csv) found this rule firing on
# almost every turn lacking a literal "THIS IS" — 808 false positives,
# precision 0.64 despite recall ~1.00. First attempt added a "continuation
# opener" exemption (YES/ROGER/OK/etc. at the start of a short reply). That
# was tested against the corpus and REJECTED: it had zero effect on the 808
# false positives (none of them started with those words) and instead
# converted 33 genuine true positives into false negatives, making the rule
# net worse (F1 0.78 -> 0.77). Removed.
#
# 2026-07 fix, v2 (kept): inspecting the actual 808 false-positive texts
# showed 797 of them (98.6%) were single anonymised placeholder tokens —
# "VTS", "PILOT", "VESSEL", "VTS/PILOT" — used by this corpus's annotation
# convention as a minimal station self-identification, not real prose. The
# original regex requires a trailing word after an all-caps token
# (`^[A-Z]{2,}\s`), so a bare one-word identifier never matched. Added a
# dedicated bare-identifier pattern for this. Verified against gold labels:
# FP 808 -> 10, TP 1417 (unchanged), FN 3 (unchanged) => F1 0.78 -> 0.995.
_BARE_IDENTIFIER = re.compile(r'^[A-Z]{2,}(/[A-Z]{2,})?\.?$')


def _has_identification(text):
    """V1.1 — Message must open with vessel/station identification.

    This is the CORPUS standard (the default). See IDENTIFICATION_STANDARDS
    below for why a second, procedural standard exists alongside it.
    """
    t = text.strip()
    if _BARE_IDENTIFIER.match(t):
        return True                         # anonymised single-token station ID (e.g. "VTS", "PILOT")
    return (
        bool(re.search(r'\bTHIS IS\b|\bMAYDAY\b|\bPAN PAN\b|\bSECURITE\b', t, re.I))
        or bool(re.match(r'^[A-Z]{2,}\s', t))
    )


# ═════════════════════════════════════════════════════════════════════════════
# IDENTIFICATION_STANDARDS — V1.1 has two defensible readings
# ═════════════════════════════════════════════════════════════════════════════
#
# 2026-08-25. Running V1.1 over the 105-scenario practice corpus — the first
# REAL-NAME transcripts it had seen — flagged 358 of 649 turns (55%). 82% of
# those named a station or vessel outright ("Motor vessel Viking, Jersey VTS.
# Position is ...") and 95% were continuation turns. That looks like
# over-flagging, and by general SMCP procedure it is: "[station called] THIS IS
# [station calling]" is the CALLING format, governing the initial call and the
# answering turn that establishes contact, not every subsequent over.
#
# But the project's own annotated corpus disagrees, and it does so
# deliberately. Measured over its 397 turns:
#
#   * 0 of 397 turns contain "this is" — not one, anywhere
#   * 294 coded as V1.1 violations; 103 coded compliant, and ALL 103 of those
#     are bare anonymised placeholder tokens ("VTS")
#   * the gold rule reduces exactly to: bare placeholder OR contains "this is"
#   * the coders applied it to continuation turns throughout — and the schema
#     offers an "n/a" value (which gold_loader skips as not-applicable) that
#     they did NOT use on those turns, setting Expected=1 / Observed=0 instead
#
# So the human coders required the proword on every coded turn as a judgement,
# not an oversight. Relaxing V1.1 to the procedural reading scores, on gold:
#
#   corpus standard (default)          P 1.000  R 0.997  F1 0.998
#   procedural: broadened pattern      P 1.000  R 0.333  F1 0.500
#   procedural: pattern + position     P 0.000  R 0.000  F1 0.000
#
# Both readings are defensible; which one governs is a WP4.4 question, not a
# code question. So neither is hardcoded. "corpus" stays the default so the
# published F1 keeps describing the shipped behaviour, and "procedural" is
# available for anyone assessing against SMCP procedure directly.
#
# CAVEAT worth carrying: that 0.998 is close to degenerate. Because no turn in
# the corpus contains "this is", the rule collapses to "is this a bare
# placeholder token?" — accurate to the coding standard, but not evidence of a
# discriminating rule. The corpus also cannot fully separate "coders require
# the proword everywhere" from "no operator ever used it, so the coders never
# had to judge a compliant continuation". The n/a evidence tilts strongly to
# the former; it is not airtight.

IDENTIFICATION_STANDARDS = ("corpus", "procedural")

# Station / vessel designators that count as identification under the
# procedural standard. Deliberately a designator list rather than a proper-noun
# heuristic: Title-Case matching would fire on "Position", "Next" and
# "Destination", reintroducing false positives from the other direction.
_ID_DESIGNATOR = re.compile(
    r'^[^.?!]{0,70}?\b('
    r'VTS|VTSO|MV|M/V|MS|MT|SS|'
    r'MOTOR\s+VESSEL|MOTOR\s+TANKER|VESSEL|PILOT|COASTGUARD|RESCUE|RADIO'
    r')\b',
    re.I,
)

# Turn index within an exchange at which identification stops being required
# under the procedural standard. 0 = initial call, 1 = answering turn that
# completes contact establishment. From 2 onward the exchange is established.
_CONTACT_ESTABLISHED_AFTER = 2


def _has_identification_procedural(text):
    """V1.1 pattern under the procedural standard.

    Everything the corpus standard accepts, plus a station/vessel designator
    inside the opening clause — so "Motor vessel Viking, Jersey VTS." counts as
    identification without the literal proword.

    The designator must fall within the first clause (bounded by the first
    . ? or !) so a turn that names a vessel only deep in its body — "Be aware
    of vessel Mike November coming into port" — is not credited with having
    identified itself.
    """
    if _has_identification(text):
        return True
    return bool(_ID_DESIGNATOR.match(text.strip()))


def _identification_check(text, ctx):
    """V1.1 dispatch — applies whichever standard the caller selected.

    Under "procedural", returns True (compliant) once contact is established.
    Note it returns compliant rather than being skipped by an only_if guard:
    only_if would also drop the turn from checks_run and quietly shrink the
    denominator, whereas a continuation turn genuinely passes this rule.

    Not to be confused with the 2026-07 "continuation opener" experiment, which
    was tried and REJECTED: that keyed off opener WORDS (YES/ROGER/OK) and cost
    33 true positives for no false-positive gain. This keys off exchange
    position — the mechanism V1.2's docstring already identified as the real
    fix — and is opt-in rather than replacing the evaluated default.
    """
    if ctx.get("identification_standard", "corpus") != "procedural":
        return _has_identification(text)
    if ctx.get("position", 0) >= _CONTACT_ESTABLISHED_AFTER:
        return True
    return _has_identification_procedural(text)


# ── V1.2 ─────────────────────────────────────────────────────────────────────
def _has_addressee(text):
    """V1.2 — Transmission should name the called station before THIS IS.

    SMCP calling format: [ADDRESSEE], THIS IS [CALLING STATION] …
    If THIS IS appears with nothing before it the addressee is missing.
    Emergency openers (MAYDAY, PAN PAN, SECURITE) are exempt.

    KNOWN LIMITATION (found 2026-07 against the real annotated VHF training
    corpus, see eval_results_real.csv): this rule's only_if guard (below, in RULES)
    requires the literal string "THIS IS" to already be present before it
    evaluates anything — recall on real transcripts was 0.00 (1/379 caught)
    because most real violations skip the calling convention entirely rather
    than getting the word order wrong within it. A real fix needs the engine
    to know whether an utterance is the OPENING turn of an exchange (exchange
    position), which analyse_utterances() does not track for arbitrary typed/
    spoken/uploaded input today. Do not "fix" this with a broader lexical
    regex alone — that was tried and rejected here because it overfits to
    this corpus's anonymisation convention (Vessel/Station/Pilot/Tug tokens)
    rather than generalising to real vessel and station names. Fixing this
    properly is scoped as its own follow-up: thread exchange-position (first
    turn vs. continuation) through from the Upload/Practice Mode callers.
    """
    t = text.strip()
    idx = t.upper().find("THIS IS")
    if idx < 0:
        return True                         # rule only applies when THIS IS present
    before = t[:idx].strip().rstrip(",; ")
    return len(before.split()) >= 1         # at least one addressee word required


# ── V2.1 ─────────────────────────────────────────────────────────────────────
def _has_question_marker(text):
    """V2.1 — Question transmissions must be prefixed with QUESTION marker.

    SMCP requires: QUESTION — [what/where/when/who/how/which/why …]
    """
    return bool(re.search(r'\bQUESTION\b', text, re.I))


# ── V2.5 ─────────────────────────────────────────────────────────────────────
def _has_request_marker(text):
    """V2.5 — Requests / information-seeking transmissions need an SMCP message marker.

    2026-07 bug fix: this regex checked for the word 'ADVISE' (a verb), but the
    real SMCP message marker is 'ADVICE' (a noun) — as originally
    written the rule could never match that corpus variable at all (see
    corpus_mapping.py, mm_advice). Both forms are now matched.
    """
    return bool(re.search(
        r'\bREQUEST\b|\bADVISE\b|\bADVICE\b|\bCONFIRM\b|\bREPORT\b|\bINFORM\b'
        r'|\bINFORMATION\b|\bINSTRUCTION\b|\bWARNING\b|\bANSWER\b',
        text, re.I
    ))


# ── V2.7 ─────────────────────────────────────────────────────────────────────
# 2026-07-27 POLARITY FIX — this rule was inverted, not merely noisy.
#
# Diagnosis: V2.7 is mapped (corpus_mapping.RULE_TO_CORPUS_KEYS) to two corpus
# variables, `mm_intention` and `modal_verbs`. Checking the gold annotations
# directly shows both carry Expected=0 on all 294 annotated turns — i.e. both
# are DISCOURAGED behaviours, violated when the feature is PRESENT. Further,
# `mm_intention` has zero violations anywhere in the corpus, so 100% of this
# rule's gold signal comes from `modal_verbs` alone.
#
# The previous implementation did the exact opposite on both counts: it
# required an intention marker to be present and flagged its ABSENCE, using a
# lexicon (INTEND TO / WILL / AM / PROCEEDING) that wasn't the corpus's modal
# list. Result: 154 FP / 42 FN, precision 0.089, F1 0.133 — the single largest
# false-positive source in the engine.
#
# Rewritten as a discouraged-practice check: compliant when NO modal verb is
# present. Measured on maritime_vhf_corpus.xlsx (397 turns / 294 annotated):
#   before            TP 15  FP 154  FN 42   P 0.089  R 0.263  F1 0.133
#   modals w/o WILL   TP 30  FP   2  FN 27   P 0.938  R 0.526  F1 0.674
#   modals w/ WILL    TP 57  FP   2  FN  0   P 0.966  R 1.000  F1 0.983  ← kept
# WILL is included because it is a modal auxiliary and because the residual
# FNs of the no-WILL variant were dominated by it ("I will check", "the pilot
# will give you"). Note this is the same token that made the OLD rule noisy —
# it was only noisy there because that rule flagged WILL's absence.
#
# HONEST CAVEAT for write-up: recall 1.000 means this rule now reproduces the
# annotator's decision procedure almost exactly. That is expected — "use of
# modal verbs" is a *definitionally lexical* variable, so a lexicon match is
# near-deterministic rather than an inference. Do not present 0.983 as
# evidence of a strong model; present it as evidence that this variable is
# fully rule-detectable, which is itself the useful finding.
#
# Contracted negatives (won't, can't) are deliberately excluded — V4.3 owns
# contracted forms, and including them here changed nothing measurably
# (identical TP/FP/FN) while double-counting one utterance across two rules.
_MODAL_VERBS = re.compile(
    r"\b(WILL|MAY|MIGHT|COULD|SHOULD|WOULD|SHALL|CAN|MUST|"
    r"HAVE TO|HAS TO|HAD TO|OUGHT TO)\b", re.I)


def _no_modal_verbs(text):
    """V2.7 — Modal verbs are an unrecommended practice in SMCP.

    SMCP favours direct, unambiguous statements of fact and instruction over
    hedged modal constructions ("you may contact…", "you will have to…"),
    which leave the required action open to interpretation.

    Compliant (True) when no modal verb is present.
    """
    return not bool(_MODAL_VERBS.search(text))


# ── V3.1 ─────────────────────────────────────────────────────────────────────
def _sentence_not_complex(text):
    """V3.1 — Transmissions should be short; flag if over 40 words."""
    return len(text.split()) <= 40


# ── V4.2 ─────────────────────────────────────────────────────────────────────
# 2026-07-27 RECALL FIX — V4.2 was missing two thirds of its own gold signal.
#
# Diagnosis: V4.2 is mapped to three corpus variables — `proword_copy_that`,
# `proword_roger_that`, and `forms_of_politeness`. On the annotated corpus
# those contribute 2, 0 and 150 violations respectively: 150 of 152 (98.7%) of
# this rule's entire gold signal is FORMS OF POLITENESS. The previous
# implementation checked only the ok/yeah/roger-that colloquial family and
# explicitly excluded politeness forms ("they are non-standard but not
# operationally harmful"), so it could never fire on the variable responsible
# for almost all of its labels. Recall was 0.120.
#
# That editorial judgement is also not the corpus's: the WP4.3 annotators
# coded FORMS OF POLITENESS with Expected=0 on every annotated turn — i.e.
# politeness IS treated as a deviation from SMCP, whether or not it is
# operationally dangerous. The rule now follows the annotation scheme it is
# being scored against.
#
# Measured on maritime_vhf_corpus.xlsx (397 turns / 294 annotated):
#   before (colloquial only)      TP  18  FP  7  FN 132  P 0.720  R 0.120  F1 0.206
#   + please/thank you/thanks     TP  82  FP  7  FN  68  P 0.921  R 0.547  F1 0.686
#   + greetings/welcome           TP 140  FP 11  FN  10  P 0.927  R 0.933  F1 0.930  ← kept
#   + sorry (widest tested)       TP 140  FP 11  FN  10  — identical, so rejected
#     as unnecessary lexicon growth with no measured benefit.
#
# Residual errors are annotator-boundary cases rather than rule failures:
# "Vessel. Station VTS. Good morning." is gold-compliant while "Vessel.
# Station VTS. Morning. Morning." is a gold violation. 11 FP / 10 FN out of
# 150 is within that labelling noise and was not chased further.
_COLLOQUIAL = [
    r'\bOKAY\b', r'\bOK\b', r'\bYEP\b', r'\bYEAH\b', r'\bSURE\b',
    r'\bNO PROBLEM\b', r'\bROGER THAT\b', r'\bCOPY THAT\b',
    r'\bHUH\b', r'\bGOTCHA\b', r'\bYUP\b', r'\bNOPE\b',
    r'\bABSOLUTELY\b', r'\bDEFINITELY\b',
]

_POLITENESS = [
    r'\bPLEASE\b', r'\bTHANK YOU\b', r'\bTHANKS\b',
    r'\bGOOD MORNING\b', r'\bGOOD AFTERNOON\b', r'\bGOOD EVENING\b',
    r'\bGOOD DAY\b', r'\bWELCOME\b',
]


def _no_colloquial(text):
    """V4.2 — No colloquial expressions or forms of politeness.

    Two families, both coded as deviations by the WP4.3 corpus:
      · colloquial / non-standard acknowledgements (ok, yeah, roger that,
        copy that, gotcha …) — these are operationally ambiguous;
      · forms of politeness and social greetings (please, thank you, good
        morning, welcome …) — these are not dangerous, but they are not SMCP,
        and the corpus marks them as such.

    See V4.3 for contracted forms, which are handled separately.
    """
    return not any(re.search(p, text, re.I)
                   for p in _COLLOQUIAL + _POLITENESS)


# ── V4.3 ─────────────────────────────────────────────────────────────────────
def _no_contractions(text):
    """V4.3 — No contracted forms in SMCP radio communication.

    Contractions (won't, I'll, they're, etc.) are informal and non-standard
    in professional maritime radio communications.  Aligned with the Excel
    checklist's 'USE OF ABBREVIATED FORMS' observation.
    """
    contracted = [
        # Negative contractions
        r"\bwon't\b", r"\bcan't\b", r"\bdon't\b", r"\bdidn't\b",
        r"\bisn't\b", r"\baren't\b", r"\bwasn't\b", r"\bweren't\b",
        r"\bhadn't\b", r"\bhasn't\b", r"\bhaven't\b", r"\bcouldn't\b",
        r"\bshouldn't\b", r"\bwouldn't\b", r"\bmightn't\b", r"\bmustn't\b",
        r"\bshan't\b", r"\bneedn't\b",
        # Subject + verb contractions
        r"\bi'm\b", r"\byou're\b", r"\bhe's\b", r"\bshe's\b", r"\bit's\b",
        r"\bwe're\b", r"\bthey're\b",
        r"\bi've\b", r"\byou've\b", r"\bwe've\b", r"\bthey've\b",
        r"\bi'll\b", r"\byou'll\b", r"\bhe'll\b", r"\bshe'll\b",
        r"\bwe'll\b", r"\bthey'll\b",
        r"\bi'd\b", r"\byou'd\b", r"\bhe'd\b", r"\bshe'd\b",
        r"\bwe'd\b", r"\bthey'd\b",
        r"\bi've\b", r"\bthat's\b", r"\bthere's\b", r"\bhere's\b",
    ]
    return not any(re.search(p, text, re.I) for p in contracted)


# ── V5.1 ─────────────────────────────────────────────────────────────────────
def _proper_prowords(text):
    """V5.1 — OVER and OUT must not be used together.

    OVER = expecting a reply.  OUT = ending the exchange.
    'OVER AND OUT' is non-standard and contradictory.
    """
    return not bool(re.search(r'\bOVER AND OUT\b', text, re.I))


# ── V5.2 ─────────────────────────────────────────────────────────────────────
def _say_again_not_repeat(text):
    """V5.2 — SAY AGAIN must be used to request retransmission, not REPEAT.

    In SMCP, REPEAT is reserved for naval gunnery ('fire again').
    The correct proword for 'please say that again' is SAY AGAIN.
    Aligned with the Excel checklist's 'USE OF PROWORDS (say again)' observation.
    """
    bad_repeat = [
        r'\bPLEASE REPEAT\b',
        r'\bREPEAT PLEASE\b',
        r'\bREPEAT THAT\b',
        r'\bREPEAT LAST\b',
        r'\bCAN YOU REPEAT\b',
        r'\bCOULD YOU REPEAT\b',
        r'\bREPEAT\?\s*$',          # bare "REPEAT?" at end of transmission
        r'^\s*REPEAT\s*[,.]?\s*$',  # standalone "REPEAT" as the whole transmission
    ]
    return not any(re.search(p, text, re.I) for p in bad_repeat)


# ── V5.3 ─────────────────────────────────────────────────────────────────────
def _digit_by_digit(text):
    """V5.3 — Numbers above nine must be spoken as individual digits, not compound words.

    Correct  : 'one two zero' (for 120), 'two seven zero' (for 270)
    Incorrect: 'one hundred and twenty', 'two hundred and seventy'

    Complementary with the Excel checklist's 'SPELLING OUT DIGITS SEPARATELY'
    check, which positively identifies correct digit words (zero … nine).
    Both checks target the same SMCP requirement from opposite directions:
      Excel detects correct usage (zero–nine present = good).
      V5.3 flags incorrect usage (compound number words = violation).
    No contradiction exists between the two checks.
    """
    compound = [
        r'\bTEN\b', r'\bELEVEN\b', r'\bTWELVE\b', r'\bTHIRTEEN\b',
        r'\bFOURTEEN\b', r'\bFIFTEEN\b', r'\bSIXTEEN\b', r'\bSEVENTEEN\b',
        r'\bEIGHTEEN\b', r'\bNINETEEN\b', r'\bTWENTY\b', r'\bTHIRTY\b',
        r'\bFORTY\b', r'\bFIFTY\b', r'\bSIXTY\b', r'\bSEVENTY\b',
        r'\bEIGHTY\b', r'\bNINETY\b', r'\bHUNDRED\b', r'\bTHOUSAND\b',
    ]
    return not any(re.search(p, text, re.I) for p in compound)


# ═════════════════════════════════════════════════════════════════════════════
# RULE TABLE
# ═════════════════════════════════════════════════════════════════════════════
# Each entry:
#   variable_id      SMCP variable reference
#   theme            one of the 7 compliance themes
#   domain           IALA V-103 domain
#   risk             "Critical" | "High" | "Advisory"
#   description      what went wrong (shown in dashboard)
#   expected         correct SMCP phrasing (shown in dashboard)
#   check            function(text) → True = compliant, False = violation
#   check_is_positive True for all current rules (flag when check returns False)
#   only_if          optional lambda(text) → bool; skip rule when False

RULES = [

    # ── Message Structure ─────────────────────────────────────────────────────
    {
        "variable_id": "V1.1",
        "theme":        "Message Structure",
        "domain":       "Traffic Organisation",
        "risk":         "Critical",
        "description":  "Message does not open with proper vessel/station identification.",
        "expected":     "THIS IS [vessel name] — or open with MAYDAY / PAN PAN / SECURITE",
        "check":             _identification_check,
        "needs_context":     True,   # receives (text, ctx): identification_standard + position
        "check_is_positive": True,
    },
    {
        "variable_id": "V1.2",
        "theme":        "Message Structure",
        "domain":       "Traffic Organisation",
        "risk":         "Advisory",
        "description":  "Called station (addressee) not named before THIS IS.",
        "expected":     "[ADDRESSEE], THIS IS [CALLING STATION] — state who you are calling first",
        "check":             _has_addressee,
        "check_is_positive": True,
        "only_if": lambda t: (
            bool(re.search(r'\bTHIS IS\b', t, re.I))
            and not bool(re.search(r'\bMAYDAY\b|\bPAN PAN\b|\bSECURITE\b', t, re.I))
        ),
    },

    # ── Message Markers ───────────────────────────────────────────────────────
    {
        "variable_id": "V2.1",
        "theme":        "Message Markers",
        "domain":       "Traffic Organisation",
        "risk":         "High",
        "description":  "Question transmission missing QUESTION message marker.",
        "expected":     "QUESTION — [your question here]",
        "check":             _has_question_marker,
        "check_is_positive": True,
        "only_if": lambda t: bool(re.search(
            r'\b(what|where|when|who|how|which|why)\b.*\?'
            r'|\?\s*$',
            t, re.I
        )),
    },
    {
        "variable_id": "V2.5",
        "theme":        "Message Markers",
        "domain":       "Traffic Organisation",
        "risk":         "High",
        "description":  "Request or information-seeking transmission missing required SMCP message marker.",
        "expected":     "REQUEST / ADVISE / CONFIRM / INFORMATION / INSTRUCTION / WARNING",
        "check":             _has_request_marker,
        "check_is_positive": True,
        # 2026-07 fix: the original guard only fired on literal question phrasing
        # ("?", "can you", "do you"), but 212/216 (98%) of the real gold V2.5
        # violations are declarative VTS instructions/advice/information turns
        # ("Please call me back...", "Proceed and...", "Pilotage confirmed...")
        # that never match a question pattern -- so the check almost never ran.
        # Broadened to any substantive (non-reactive) transmission; verified
        # against the corpus: F1 0.03 -> 0.35, recall 0.02 -> 0.87. Precision
        # drops (0.08 -> 0.22) because word-count alone can't perfectly
        # distinguish "needs a marker" from "doesn't" -- a known remaining
        # limitation, same class of issue as V1.2 (no exchange/move-type
        # context available to the checker).
        "only_if": lambda t: len(t.strip().split()) > 4,
    },
    {
        "variable_id": "V2.7",
        "theme":        "Unrecommended Practices",
        "domain":       "Traffic Organisation",
        "risk":         "High",
        "description":  "Modal verb used — hedged phrasing leaves the required action ambiguous.",
        "expected":     "State the action directly: 'CONTACT the pilot on channel 67' "
                        "rather than 'you may contact the pilot'",
        "check":             _no_modal_verbs,
        "check_is_positive": True,
        # 2026-07-27: the previous `only_if` word-count guard (>4 words) was
        # removed along with the polarity fix. It existed to stop the old
        # absence-based check firing on every short acknowledgement; a
        # presence-based check has no such failure mode, and keeping the guard
        # would have silently exempted short modal-bearing turns. Verified: no
        # measurable difference on this corpus (all 57 gold violations are
        # longer than 4 words), removed as dead complexity rather than for a
        # score gain.
        # Theme reassigned Message Markers -> Unrecommended Practices to match
        # WP4.4 Annex 7.1, where "Modal verbs" is Theme 4 item 16.
    },

    # ── Sentence Structure ────────────────────────────────────────────────────
    {
        "variable_id": "V3.1",
        "theme":        "Sentence Structure",
        "domain":       "Traffic Organisation",
        "risk":         "High",
        "description":  "Utterance exceeds recommended length (>40 words) — too complex for VHF.",
        "expected":     "Concise transmissions under 40 words; use simple S+V+O/Adv structure",
        "check":             _sentence_not_complex,
        "check_is_positive": True,
    },

    # ── Unrecommended Practices ───────────────────────────────────────────────
    {
        "variable_id": "V4.2",
        "theme":        "Unrecommended Practices",
        "domain":       "Port Operations",
        "risk":         "Advisory",
        "description":  "Non-standard or colloquial expression detected.",
        "expected":     "Use only SMCP-approved phrasing — avoid ok, yeah, sure, roger that, copy that",
        "check":             _no_colloquial,
        "check_is_positive": True,
    },
    {
        "variable_id": "V4.3",
        "theme":        "Unrecommended Practices",
        "domain":       "Port Operations",
        "risk":         "Advisory",
        "description":  "Contracted form detected — contractions are non-standard in SMCP.",
        "expected":     "Avoid contractions: use 'will not' not 'won't', 'I am' not 'I'm', etc.",
        "check":             _no_contractions,
        "check_is_positive": True,
    },

    # ── Prowords & Preventing Ambiguity ───────────────────────────────────────
    {
        "variable_id": "V5.1",
        "theme":        "Prowords & Preventing Ambiguity",
        "domain":       "Traffic Organisation",
        "risk":         "Advisory",
        "description":  "Non-standard proword usage: OVER and OUT used together.",
        "expected":     "Use OVER (expecting reply) or OUT (ending exchange) — never both together",
        "check":             _proper_prowords,
        "check_is_positive": True,
    },
    {
        "variable_id": "V5.2",
        "theme":        "Prowords & Preventing Ambiguity",
        "domain":       "Traffic Organisation",
        "risk":         "Advisory",
        "description":  "REPEAT used as a retransmission request — correct proword is SAY AGAIN.",
        "expected":     "SAY AGAIN — not REPEAT — when requesting retransmission",
        "check":             _say_again_not_repeat,
        "check_is_positive": True,
        "only_if": lambda t: bool(re.search(r'\bREPEAT\b', t, re.I)),
    },
    {
        "variable_id": "V5.3",
        "theme":        "Prowords & Preventing Ambiguity",
        "domain":       "Traffic Organisation",
        "risk":         "Advisory",
        "description":  "Compound number word used — numbers above nine must be spoken digit-by-digit.",
        "expected":     "Speak all numbers as individual digits: 'one two zero' not 'one hundred and twenty'",
        "check":             _digit_by_digit,
        "check_is_positive": True,
    },
]


# ═════════════════════════════════════════════════════════════════════════════
# ANALYSIS ENGINE
# ═════════════════════════════════════════════════════════════════════════════

def _parse_ts(ts_str):
    """Convert a timestamp string to sortable seconds. Returns None if unparseable."""
    ts = str(ts_str).strip()
    m = re.match(r"^(\d+):(\d+)(?::(\d+))?$", ts)
    if m:
        h, mn, s = m.group(1), m.group(2), m.group(3) or "0"
        return int(h) * 3600 + int(mn) * 60 + int(s)
    if re.match(r"^\d+(\.\d+)?$", ts):
        return float(ts)
    return None


def _speaker_matches(speaker, wanted):
    """True if ``speaker`` names one of the roles in ``wanted``.

    Speaker labels in this project are not standardised across sources: the
    practice scenarios use bare "VESSEL" / "VTS", the annotated corpus uses
    "VTS", "PILOT", "VESSEL", "VTS/PILOT", and free-text uploads carry
    whatever a human typed ("Station VTS", "VTSO", "Jersey VTS"). Matching is
    therefore case-insensitive substring containment rather than equality, so
    a filter of {"VTS"} catches all of the above without the caller having to
    enumerate every local variant.

    Substring matching is safe for the role words actually in use here —
    "VTS" is not a substring of "VESSEL", "PILOT" or "OOW" — but it is not a
    general-purpose speaker resolver. A future caller adding a role whose name
    contains another role's name would need exact-token matching instead.
    """
    s = str(speaker).upper()
    return any(str(w).upper() in s for w in wanted)


def analyse_utterances(rows, *, score_speakers=None, identification_standard="corpus"):
    """
    Analyse a list of utterance dicts and return a structured compliance report.

    Input
    -----
    rows : list of dicts, each with at least one of:
           'utterance', 'text', 'message', 'transcript'
           Optional: 'speaker', 'timestamp' / 'time' / 'ts', 'exchange_type'

    score_speakers : iterable of role names, or None (default)
        None  — score every turn. This is the original behaviour and remains
                the default so existing callers, stored sessions and the eval
                harnesses are unaffected.
        e.g. {"VTS"} — score only turns whose speaker matches (see
                _speaker_matches). Non-matching turns are still returned in
                ``utterances``, in order, so the transcript reads as a dialogue,
                but they are marked scored=False / risk_level="Context", draw no
                violations, and are excluded from every denominator: checks_run,
                theme_scores, total_utterances and the compliance rates.

        The VTS-only case exists because in the scenario corpus the VESSEL side
        is a fixed, already-correct scripted prompt — scoring it measures the
        script, not the operator, and dilutes the operator's real compliance
        rate with turns they did not produce. All 11 rules judge a single turn's
        text in isolation, so excluding a turn from scoring costs the remaining
        rules no information.

    identification_standard : "corpus" (default) or "procedural"
        Which reading of V1.1 to apply. See the IDENTIFICATION_STANDARDS block
        above for the evidence behind both.

        "corpus"     — the annotated corpus's coding standard: the literal
                       THIS IS proword is required on every turn. This is what
                       the project's human coders applied and what V1.1's
                       published F1 of 0.998 was measured against, so it stays
                       the default.
        "procedural" — the SMCP calling-format reading: identification is
                       required on the initial call and the answering turn that
                       establishes contact, and an addressee + calling-station
                       pair counts even without the proword. Scores far worse
                       against gold (F1 0.000) precisely because gold encodes
                       the other standard — that is disagreement, not a bug.

    Output
    ------
    dict with keys:
        utterances     — enriched list (sorted by timestamp if present); each
                         carries 'scored' (bool) and 'exchange_position' (int)
        violations     — flat list of all violation records
        kpi            — summary metrics dict
        theme_scores   — compliance % per theme (None = theme not exercised)
        ts_present     — True if a timestamp column was detected
        ts_sorted      — True if rows were reordered by timestamp
        speaker_filter — {'active', 'roles', 'scored', 'context'}. When active
                         and 'scored' is 0, no turn matched the filter — almost
                         always a mislabelled or speaker-less upload rather than
                         a perfectly silent VTS. Callers should surface that
                         rather than report 0% or 100% compliance.
    """
    wanted = list(score_speakers) if score_speakers else []

    if identification_standard not in IDENTIFICATION_STANDARDS:
        # Fail loudly. A typo silently falling back to "corpus" would produce a
        # plausible-looking report measured against the standard the caller did
        # not ask for — the exact failure mode this flag exists to prevent.
        raise ValueError(
            f"identification_standard must be one of {IDENTIFICATION_STANDARDS}, "
            f"got {identification_standard!r}"
        )
    # ── Detect timestamp column ───────────────────────────────────────────────
    ts_key = next(
        (k for k in (rows[0].keys() if rows else [])
         if "time" in k.lower() or k.lower() == "ts"),
        None,
    )
    ts_present = ts_key is not None

    # ── Detect exchange_type column ───────────────────────────────────────────
    et_key = next(
        (k for k in (rows[0].keys() if rows else [])
         if k.lower() in ("exchange_type", "exchange type", "type",
                           "category", "exchange")),
        None,
    )

    ts_sorted = False
    if ts_present:
        parsed = [_parse_ts(r.get(ts_key, "")) for r in rows]
        if all(p is not None for p in parsed):
            paired         = sorted(zip(parsed, range(len(rows)), rows), key=lambda x: x[0])
            original_order = [x[1] for x in paired]
            rows           = [x[2] for x in paired]
            ts_sorted      = original_order != list(range(len(rows)))

    # ── Detect exchange-id column ─────────────────────────────────────────────
    # Only consulted under the procedural standard, which needs to know whether
    # a turn opens an exchange or continues one. If rows carry an exchange
    # identifier, positions restart per exchange.
    #
    # LIMITATION, stated plainly: with no such column the whole upload counts
    # as ONE exchange, so only its first two turns are treated as opening. A
    # flat file holding several exchanges back to back will therefore UNDER-flag
    # the openings of the second and subsequent ones. That is the deliberate
    # trade — the alternative, guessing exchange boundaries from content, is
    # the kind of heuristic that produced the over-flagging in the first place.
    # Callers that know their boundaries should emit an exchange_id column.
    ex_key = next(
        (k for k in (rows[0].keys() if rows else [])
         if str(k).lower() in ("exchange_id", "exchangeid", "exchange_no",
                               "exchange_number", "scenario_id", "conversation_id")),
        None,
    )

    enriched       = []
    all_violations = []
    ex_seen        = {}          # exchange key -> turns counted so far
    theme_counts   = {r["theme"]: {"total": 0, "violations": 0} for r in RULES}
    utt_id         = 0
    # 2026-08-24: check-level counters. `compliance_rate` below is all-or-nothing
    # per utterance (a turn counts only if it drew zero flags), which collapses to
    # 0.0 on any real transcript because V1.1 and V2.5 between them flag nearly
    # every turn. That number cannot show improvement and is not discriminative,
    # so we now also report the graded measure the heatmap was already using:
    # how many individual rule-checks passed out of those that actually ran.
    checks_run     = 0
    checks_failed  = 0

    for row in rows:
        text = str(
            row.get("utterance") or row.get("text") or
            row.get("message")   or row.get("transcript") or
            next(iter(row.values()), "")
        ).strip()
        if not text:
            continue

        utt_id       += 1
        speaker       = str(row.get("speaker", "UNKNOWN")).strip() or "UNKNOWN"
        timestamp     = str(row.get("timestamp") or row.get("time") or row.get("ts", "")).strip()
        exchange_type = str(row.get(et_key, "")).strip() if et_key else ""

        # A turn outside the speaker filter is kept for context but contributes
        # nothing to any count. Note this skips the rule loop entirely, so it
        # never touches theme_counts or checks_run — the filter changes the
        # denominators, not just which violations get reported.
        scored = _speaker_matches(speaker, wanted) if wanted else True

        # Position within this turn's exchange. Counted over ALL turns, scored
        # or not: the vessel side still occupies a position in the dialogue, so
        # skipping it would make a VTS reply look like the opening call.
        ex_id    = str(row.get(ex_key, "")).strip() if ex_key else ""
        position = ex_seen.get(ex_id, 0)
        ex_seen[ex_id] = position + 1

        utt_violations = []
        ctx = {
            "position":                position,
            "speaker":                 speaker,
            "exchange_id":             ex_id,
            "identification_standard": identification_standard,
        }

        for rule in (RULES if scored else []):
            if "only_if" in rule and not rule["only_if"](text):
                continue                            # applicability guard

            theme_counts[rule["theme"]]["total"] += 1
            checks_run += 1
            compliant = (rule["check"](text, ctx) if rule.get("needs_context")
                         else rule["check"](text))

            if rule["check_is_positive"] and not compliant:
                theme_counts[rule["theme"]]["violations"] += 1
                checks_failed += 1
                v = {
                    "utterance_id":  utt_id,
                    "variable_id":   rule["variable_id"],
                    "theme":         rule["theme"],
                    "domain":        rule["domain"],
                    "risk":          rule["risk"],
                    "description":   rule["description"],
                    "expected_smcp": rule["expected"],
                    "text_excerpt":  text[:120] + ("…" if len(text) > 120 else ""),
                }
                utt_violations.append(v)
                all_violations.append(v)

        enriched.append({
            "id":            utt_id,
            "speaker":       speaker,
            "timestamp":     timestamp,
            "exchange_type": exchange_type,
            "text":          text,
            "scored":        scored,
            "exchange_position": position,
            "violations":    utt_violations,
            "risk_level": (
                "Context"  if not scored else
                "Critical" if any(v["risk"] == "Critical" for v in utt_violations) else
                "High"     if any(v["risk"] == "High"     for v in utt_violations) else
                "Advisory" if utt_violations else
                "OK"
            ),
        })

    # ── KPI ───────────────────────────────────────────────────────────────────
    # When the speaker filter is active these counts cover the SCORED turns
    # only. Context turns are reported separately as context_utterances so a
    # rate is never computed over turns the operator did not produce.
    scored_utts = [u for u in enriched if u["scored"]]
    total_utt   = len(scored_utts)
    context_utt = len(enriched) - total_utt
    critical  = sum(1 for v in all_violations if v["risk"] == "Critical")
    high      = sum(1 for v in all_violations if v["risk"] == "High")
    advisory  = sum(1 for v in all_violations if v["risk"] == "Advisory")
    clean_utt = sum(1 for u in scored_utts if not u["violations"])
    compliance = round(clean_utt / total_utt * 100, 1) if total_utt else 0.0
    checks_passed    = checks_run - checks_failed
    check_compliance = (round(checks_passed / checks_run * 100, 1)
                        if checks_run else 0.0)

    theme_scores = {}
    for theme, counts in theme_counts.items():
        if counts["total"] == 0:
            theme_scores[theme] = None          # theme not exercised in this session
        else:
            theme_scores[theme] = round(
                (1 - counts["violations"] / counts["total"]) * 100, 1
            )

    return {
        "utterances":   enriched,
        "violations":   all_violations,
        "ts_present":   ts_present,
        "ts_sorted":    ts_sorted,
        "speaker_filter": {
            "active":  bool(wanted),
            "roles":   list(wanted),
            "scored":  total_utt,
            "context": context_utt,
        },
        # Which V1.1 reading produced these numbers. Surfaced so a stored or
        # exported report can never be compared against one measured under the
        # other standard without the difference being visible.
        "identification_standard": identification_standard,
        "kpi": {
            # Graded headline: rule-checks passed / rule-checks actually run.
            # This is the number that moves as an operator improves.
            "check_compliance_rate": check_compliance,
            "checks_run":            checks_run,
            "checks_passed":         checks_passed,
            "checks_failed":         checks_failed,

            # Strict measure: turns that drew no flag at all. Kept because it is
            # a legitimate (if severe) view, but no longer the headline.
            "clean_turn_rate":      compliance,
            "clean_utterances":     clean_utt,

            # `compliance_rate` retains its original all-or-nothing meaning so
            # sessions already stored in Supabase/SQLite stay comparable. Do not
            # repoint this key at check_compliance_rate — history would silently
            # change meaning mid-table.
            "compliance_rate":      compliance,

            # Scored turns only when a speaker filter is active. Context turns
            # are counted separately rather than folded in here, so no rate is
            # ever divided by turns that were never assessed.
            "total_utterances":     total_utt,
            "context_utterances":   context_utt,
            "total_violations":     len(all_violations),
            "critical_violations":  critical,
            "high_violations":      high,
            "advisory_violations":  advisory,
        },
        "theme_scores": theme_scores,
    }
