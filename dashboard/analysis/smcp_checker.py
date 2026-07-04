"""
smcp_checker.py — Rule-based SMCP compliance engine

Checks each utterance against SMCP variables across 7 themes.
Returns structured violation records compatible with the dashboard's
Transcript Viewer and Compliance Analysis pages.

Rule inventory (11 automatic rules):
  V1.1  Calling station identification (THIS IS / distress opener)
  V1.2  Addressee stated before THIS IS
  V2.1  QUESTION marker present when asking a question
  V2.5  REQUEST / ADVISE / CONFIRM present in request transmissions
  V2.7  INTEND TO / WILL present in intention statements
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
USE OF MODAL VERBS / intention → V2.7
SPELLING OUT DIGITS SEPARATELY → V5.3 (complementary: Excel detects
  (zero, one, two … nine)         correct digit words as positive;
                                  V5.3 flags compound words as wrong —
                                  both sides of the same coin, no conflict)
USE OF ABBREVIATED FORMS       → V4.3
USE OF PROWORDS (say again)    → V5.2
FORMS OF POLITENESS            → V4.2 (please/thank you are advisory; slang
  (please, thank you, ok, yeah)   such as ok/yeah flagged as violations)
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
    """V1.1 — Message must open with vessel/station identification."""
    t = text.strip()
    if _BARE_IDENTIFIER.match(t):
        return True                         # anonymised single-token station ID (e.g. "VTS", "PILOT")
    return (
        bool(re.search(r'\bTHIS IS\b|\bMAYDAY\b|\bPAN PAN\b|\bSECURITE\b', t, re.I))
        or bool(re.match(r'^[A-Z]{2,}\s', t))
    )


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
def _has_intent_marker(text):
    """V2.7 — Intention statements need INTEND TO / WILL / AM / I AM.

    2026-07 fix: the corpus variable this rule is mapped to also covers 'USE OF
    MODAL VERBS' (may/might/could/should/have to) — see corpus_mapping.py,
    modal_verbs — but the regex never checked for them. Added below.
    """
    return bool(re.search(
        r'\bINTEND(ING)? TO\b|\bWILL\b|\bI AM\b|\bAM GOING TO\b|\bPROCEEDING\b'
        r'|\bMAY\b|\bMIGHT\b|\bCOULD\b|\bSHOULD\b|\bHAVE TO\b|\bHAS TO\b',
        text, re.I
    ))


# ── V3.1 ─────────────────────────────────────────────────────────────────────
def _sentence_not_complex(text):
    """V3.1 — Transmissions should be short; flag if over 40 words."""
    return len(text.split()) <= 40


# ── V4.2 ─────────────────────────────────────────────────────────────────────
def _no_colloquial(text):
    """V4.2 — No colloquial / unrecommended expressions.

    Covers slang confirmed by the Excel observation checklist
    (ok, yeah, sure, no problem, roger that, copy that, huh, gotcha)
    as well as common training-session informalities.
    Note: polite forms such as 'please' and 'thank you' are not flagged here;
    they are non-standard but not operationally harmful.  See V4.3 for
    contracted forms.
    """
    bad = [
        r'\bOKAY\b', r'\bOK\b', r'\bYEP\b', r'\bYEAH\b', r'\bSURE\b',
        r'\bNO PROBLEM\b', r'\bROGER THAT\b', r'\bCOPY THAT\b',
        r'\bHUH\b', r'\bGOTCHA\b', r'\bYUP\b', r'\bNOPE\b',
        r'\bABSOLUTELY\b', r'\bDEFINITELY\b',
    ]
    return not any(re.search(p, text, re.I) for p in bad)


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
        "check":             _has_identification,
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
        "theme":        "Message Markers",
        "domain":       "Traffic Organisation",
        "risk":         "High",
        "description":  "Intention statement missing required SMCP marker (INTEND TO / WILL).",
        "expected":     "INTEND TO / WILL / AM PROCEEDING",
        "check":             _has_intent_marker,
        "check_is_positive": True,
        # 2026-07 fix: same root cause as V2.5 above -- 157/171 (92%) of real
        # gold V2.7 violations never matched the old narrow trigger phrases
        # ("going to", "plan to", "heading", "proceed"). Broadened the same
        # way. Verified: F1 0.02 -> 0.11, recall 0.01 -> 0.32. Still weak
        # (precision 0.10 -> 0.06) -- flagged as a remaining limitation to
        # revisit once exchange/move-type context is available, same as V2.5.
        "only_if": lambda t: len(t.strip().split()) > 4,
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


def analyse_utterances(rows):
    """
    Analyse a list of utterance dicts and return a structured compliance report.

    Input
    -----
    rows : list of dicts, each with at least one of:
           'utterance', 'text', 'message', 'transcript'
           Optional: 'speaker', 'timestamp' / 'time' / 'ts', 'exchange_type'

    Output
    ------
    dict with keys:
        utterances   — enriched list (sorted by timestamp if present)
        violations   — flat list of all violation records
        kpi          — summary metrics dict
        theme_scores — compliance % per theme (None = theme not exercised)
        ts_present   — True if a timestamp column was detected
        ts_sorted    — True if rows were reordered by timestamp
    """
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

    enriched       = []
    all_violations = []
    theme_counts   = {r["theme"]: {"total": 0, "violations": 0} for r in RULES}
    utt_id         = 0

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

        utt_violations = []

        for rule in RULES:
            if "only_if" in rule and not rule["only_if"](text):
                continue                            # applicability guard

            theme_counts[rule["theme"]]["total"] += 1
            compliant = rule["check"](text)

            if rule["check_is_positive"] and not compliant:
                theme_counts[rule["theme"]]["violations"] += 1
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
            "violations":    utt_violations,
            "risk_level": (
                "Critical" if any(v["risk"] == "Critical" for v in utt_violations) else
                "High"     if any(v["risk"] == "High"     for v in utt_violations) else
                "Advisory" if utt_violations else
                "OK"
            ),
        })

    # ── KPI ───────────────────────────────────────────────────────────────────
    total_utt = len(enriched)
    critical  = sum(1 for v in all_violations if v["risk"] == "Critical")
    high      = sum(1 for v in all_violations if v["risk"] == "High")
    advisory  = sum(1 for v in all_violations if v["risk"] == "Advisory")
    clean_utt = sum(1 for u in enriched if not u["violations"])
    compliance = round(clean_utt / total_utt * 100, 1) if total_utt else 0.0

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
        "kpi": {
            "compliance_rate":      compliance,
            "total_utterances":     total_utt,
            "total_violations":     len(all_violations),
            "critical_violations":  critical,
            "high_violations":      high,
            "advisory_violations":  advisory,
        },
        "theme_scores": theme_scores,
    }
