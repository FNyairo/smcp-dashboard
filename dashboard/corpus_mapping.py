"""
corpus_mapping.py
==================
Reconciles the REAL annotated maritime VHF taxonomy (39 variables, extracted
directly from `maritime_vhf_corpus_full.xlsx`) against the 11 rules actually
implemented in `analysis/smcp_checker.py`.

CANONICAL REFERENCE: as of 2026-07-11, `WP4.4 Activity guidelines FINAL.docx.md`
(Annex 7.1, "Updated Maritime Communication Risk Aspects") is the single
main-reference document for this project's variable list -- 36 risk aspects
across 7 themes. This 39-item CORPUS_VARIABLES list is NOT that list and
should not be edited to say "36" -- it is the raw WP4.3 human-coder annotation
codebook (empirically fixed by the real Excel column structure) that the
WP4.4 risk matrix was subsequently distilled from. The two lists are closely
related (most corpus variables map 1:1 to a WP4.4 risk aspect by name) but not
identical: this corpus list carries 3 extra codes that WP4.4 dropped/merged
(MESSAGE MARKERS: INTENTION; SPELLING OUT DIGITS SEPARATELY as a Theme-3 item
distinct from Theme-6 Digits; a duplicate FULLY WORDED REPETITION split into
instruction/advice sub-rows). See `Variable_Coverage_Tracker.md` for the full
36-item-to-corpus-variable-to-rule reconciliation table.

This is the ground truth taxonomy actually used by the human coders. It is
NOT the same as `smcp_data/variables.py`, which enumerates 37 variables about
distress/emergency procedures (MAYDAY, PAN-PAN, SECURITE, distress relay,
ROGER/WILCO misuse, phonetic alphabet, speech rate) that do not occur anywhere
in this corpus -- this corpus is routine VTS <-> vessel traffic
communication (Entering VTS area, Approaching port, Traffic info, Departure,
Pilot, Berthing, Anchoring, Other), not emergency traffic. The two taxonomies
happen to reuse the same-looking IDs (V1.1, V2.1, V4.2, ...) for unrelated
concepts -- that collision is a real defect in the codebase, documented below
and in the accompanying session note. `smcp_data/variables.py` is disconnected
from both this corpus list and the canonical WP4.4 36-item matrix; it is
flagged as known debt pending a deliberate rebuild (see HANDOVER.md / Variable_Coverage_Tracker.md), not touched in this pass.

CORPUS_VARIABLES: canonical list of the 39 real annotated variables, in the
exact order they appear in every scenario sheet (order + set is identical
across all 8 scenario tabs -- confirmed empirically).

Each entry:
    key        stable slug used everywhere else in this pipeline
    group      the merged "row 3" label in the Excel (parent variable)
    subtype    the "row 4" sub-label, if any (e.g. message marker type)
    label      human-readable full name
    rule_id    smcp_checker.py RULES variable_id this maps to, or None if the
               variable has no automatic check today (manual-assessment only)
    note       caveats about the mapping's accuracy/direction
"""

CORPUS_VARIABLES = [
    # key                                  group                              subtype                          rule_id  note
    dict(key="state_addressee",            group="STATE ADDRESSEE",           subtype=None,
         label="State addressee before THIS IS",
         rule_id="V1.2",
         note="Direct match. smcp_checker._has_addressee checks for >=1 word before 'THIS IS'."),

    dict(key="identify_calling_station",   group="IDENTIFY CALLING STATION",  subtype="(This is)",
         label="Identify calling station ('this is')",
         rule_id="V1.1",
         note="Direct match. smcp_checker._has_identification looks for 'THIS IS' / emergency openers."),

    dict(key="identify_name",              group="IDENTIFY (NAME)",          subtype="(station's name)",
         label="Identify own station by name",
         rule_id=None,
         note="No automatic check exists for verifying the *correct* station name was used (only that "
              "'THIS IS' is present, via V1.1). Would need named-entity matching against the anonymised "
              "vessel/station tokens. Currently unimplemented."),

    dict(key="use_of_over",                group="USE OF OVER",              subtype=None,
         label="Use of OVER",
         rule_id=None,
         note="NOT the same check as V5.1. V5.1 only fires on the specific bad phrase 'OVER AND OUT'; "
              "it says nothing about whether OVER was used/omitted when it should have been. Flagged as "
              "unmapped to avoid an inflated/incorrect P/R number."),

    dict(key="mm_question",                group="MESSAGE MARKERS",          subtype="QUESTION",
         label="Message marker: QUESTION",
         rule_id="V2.1",
         note="Direct match."),

    dict(key="mm_answer",                  group="MESSAGE MARKERS",          subtype="ANSWER",
         label="Message marker: ANSWER",
         rule_id="V2.5",
         note="V2.5 regex includes \\bANSWER\\b."),

    dict(key="mm_intention",               group="MESSAGE MARKERS",          subtype="INTENTION",
         label="Message marker: INTENTION",
         rule_id="V2.7",
         note="2026-07-27: contributes NO signal. This variable is coded "
              "Expected=0 on every annotated turn and has zero Expected!=Observed "
              "mismatches anywhere in the corpus, so it can neither reward nor "
              "penalise any rule. V2.7 is scored entirely by its other mapped "
              "variable, modal_verbs. Kept in the mapping for completeness; do not "
              "read V2.7's F1 as evidence about INTENTION markers."),

    dict(key="mm_instruction",             group="MESSAGE MARKERS",          subtype="INSTRUCTION",
         label="Message marker: INSTRUCTION",
         rule_id="V2.5",
         note="V2.5 regex includes \\bINSTRUCTION\\b."),

    dict(key="mm_advice",                  group="MESSAGE MARKERS",          subtype="ADVICE",
         label="Message marker: ADVICE",
         rule_id="V2.5",
         note="BUG FOUND: V2.5's regex checks for the word 'ADVISE' (verb), not 'ADVICE' (the actual SMCP "
              "message marker, a noun). As written the rule can never match this corpus variable. Mapped "
              "here for completeness but effectively non-functional until the regex is fixed."),

    dict(key="mm_information",             group="MESSAGE MARKERS",          subtype="INFORMATION",
         label="Message marker: INFORMATION",
         rule_id="V2.5",
         note="V2.5 regex includes \\bINFORMATION\\b."),

    dict(key="mm_request",                 group="MESSAGE MARKERS",          subtype="REQUEST",
         label="Message marker: REQUEST",
         rule_id="V2.5",
         note="V2.5 regex includes \\bREQUEST\\b."),

    dict(key="mm_warning",                 group="MESSAGE MARKERS",          subtype="WARNING",
         label="Message marker: WARNING",
         rule_id="V2.5",
         note="V2.5 regex includes \\bWARNING\\b."),

    dict(key="fully_worded_questions",     group="FULLY WORDED QUESTIONS",   subtype="(what, where, why, how, etc)",
         label="Fully worded questions",
         rule_id=None,
         note="Requires grammatical/semantic judgement of sentence completeness. Not automatable with regex."),

    dict(key="spelling_digits",            group="SPELLING OUT DIGITS SEPARATELY", subtype="(position, bearing, time, course, etc)",
         label="Spelling out digits separately",
         rule_id="V5.3",
         note="Complementary/inverse framing: Excel marks correct digit-by-digit usage as Observed=1; "
              "V5.3 flags compound number words (ten, twenty, hundred, ...) as violations. Both target the "
              "same SMCP rule from opposite directions -- treated as equivalent for evaluation purposes."),

    dict(key="fully_worded_answer",        group="FULLY WORDED ANSWER",      subtype="(to yes/no question)",
         label="Fully worded answer",
         rule_id=None, note="Requires grammatical judgement. Not automatable with regex."),

    dict(key="fully_worded_repetition_instr", group="FULLY WORDED REPETITION", subtype="(instruction - message markers used or not)",
         label="Fully worded repetition (instruction)",
         rule_id=None, note="Requires grammatical judgement. Not automatable with regex."),

    dict(key="fully_worded_repetition_advice", group="FULLY WORDED REPETITION", subtype="(advice - message markers used or not)",
         label="Fully worded repetition (advice)",
         rule_id=None, note="Requires grammatical judgement. Not automatable with regex."),

    dict(key="svo_structure",              group="USE OF S+V+O/AD STRUCTURE", subtype="subject + verb + object/adverb structure",
         label="Subject+Verb+Object/Adverb structure",
         rule_id=None, note="Requires syntactic parsing (POS tagging / dependency parse). Not implemented; "
              "candidate for the planned SentenceTransformer/semantic layer, not regex."),

    dict(key="simple_sentence",            group="SIMPLE SENTENCE",         subtype="(one piece of information per sentence)",
         label="Simple sentence (one piece of info per sentence)",
         rule_id="V3.1",
         note="Approximate proxy only: V3.1 is a word-count (<=40 words) ceiling, not a check for "
              "single-idea-per-sentence. Likely to under- or over-fire relative to the real variable."),

    dict(key="modal_verbs",                group="USE OF MODAL VERBS",      subtype="may, might, could, should, have to",
         label="Use of modal verbs",
         rule_id="V2.7",
         note="RESOLVED 2026-07-27. The suspicion recorded here was correct and understated: V2.7 not only "
              "checked the wrong lexicon (INTEND TO/WILL/AM/PROCEEDING instead of modal verbs), it also had "
              "the wrong polarity -- it flagged the ABSENCE of a marker, whereas this variable is coded "
              "Expected=0 throughout, i.e. a violation is a modal verb being PRESENT. V2.7 is now a "
              "discouraged-practice check on may/might/could/should/would/shall/can/must/will/have to, "
              "flagged when present. Measured on maritime_vhf_corpus.xlsx: F1 0.133 -> 0.983 "
              "(P 0.089 -> 0.966, R 0.263 -> 1.000). Caveat: this variable is definitionally lexical, so "
              "near-perfect F1 reflects that a lexicon match reproduces the annotation rule, not model skill."),

    dict(key="abbrev_wont",                group="USE OF ABBREVIATED FORMS", subtype="WON'T",
         label="Abbreviated form: WON'T",
         rule_id="V4.3",
         note="Direct match (_no_contractions covers won't)."),

    dict(key="abbrev_other",               group="USE OF ABBREVIATED FORMS", subtype="other ('ll, 're)",
         label="Abbreviated form: other contractions",
         rule_id="V4.3",
         note="Direct match (_no_contractions covers 'll/'re and other contractions)."),

    dict(key="proword_repeat",             group="USE OF PROWORDS", subtype="Repeat",
         label="Proword: Repeat", rule_id=None,
         note="No rule checks for appropriate use of the 'Repeat' proword itself (only its misuse as a "
              "retransmission request, via V5.2 -- a different corpus variable, see proword_say_again)."),

    dict(key="proword_say_again",          group="USE OF PROWORDS", subtype="Say again",
         label="Proword: Say again", rule_id="V5.2",
         note="Direct match (_say_again_not_repeat)."),

    dict(key="proword_read_back",          group="USE OF PROWORDS", subtype="Read back",
         label="Proword: Read back", rule_id=None, note="Not implemented."),

    dict(key="proword_received",           group="USE OF PROWORDS", subtype="Received",
         label="Proword: Received", rule_id=None, note="Not implemented."),

    dict(key="proword_spell",              group="USE OF PROWORDS", subtype="Spell",
         label="Proword: Spell", rule_id=None, note="Not implemented."),

    dict(key="proword_standby",            group="USE OF PROWORDS", subtype="Stand by",
         label="Proword: Stand by", rule_id=None, note="Not implemented."),

    dict(key="proword_understood",         group="USE OF PROWORDS", subtype="Understood",
         label="Proword: Understood", rule_id=None, note="Not implemented."),

    dict(key="proword_copy_that",          group="USE OF PROWORDS", subtype="Copy (that)",
         label="Proword: Copy (that)", rule_id="V4.2",
         note="'Copy that' is not an official SMCP proword; V4.2 flags it as colloquial/non-standard, which "
              "is the same judgement the corpus is recording. Direction matches."),

    dict(key="proword_roger_that",         group="USE OF PROWORDS", subtype="Roger (that)",
         label="Proword: Roger (that)", rule_id="V4.2",
         note="Same reasoning as Copy (that) -- 'Roger that' is non-standard; V4.2 flags it. Direction matches."),

    dict(key="marine_alphabet",            group="USE OF MARINE ALPHABET", subtype=None,
         label="Use of marine (ITU) phonetic alphabet", rule_id=None,
         note="Declared in smcp_data/variables.py as V6.2 but never implemented as a check in "
              "smcp_checker.py's 11-rule inventory."),

    dict(key="formal_tone",                group="FORMAL TONE OF COMMUNICATION APPROPRIATE", subtype=None,
         label="Formal tone appropriate", rule_id=None, note="Manual assessment only, per checker docstring."),

    dict(key="pace_of_speaking",           group="PACE OF SPEAKING APPROPRIATE", subtype=None,
         label="Pace of speaking appropriate", rule_id=None,
         note="Requires audio; manual assessment only. No ASR/audio pipeline exists yet."),

    dict(key="clarity_of_speech",          group="CLARITY OF SPEECH APPROPRIATE", subtype=None,
         label="Clarity of speech appropriate", rule_id=None,
         note="Requires audio; manual assessment only."),

    dict(key="local_language",             group="USE OF LOCAL LANGUAGE", subtype="when unsuitable",
         label="Use of local language when unsuitable", rule_id=None,
         note="Would need language-ID on the transcript. Not implemented."),

    dict(key="forms_of_politeness",        group="FORMS OF POLITENESS", subtype=None,
         label="Forms of politeness", rule_id="V4.2",
         note="RESOLVED 2026-07-27 -- V4.2 now checks politeness forms (please, thank you, thanks, good "
              "morning/afternoon/evening/day, welcome) alongside the colloquial family. This variable is "
              "150 of V4.2's 152 gold violations (98.7%), so excluding it was the rule's dominant error "
              "source. Measured on maritime_vhf_corpus.xlsx: F1 0.206 -> 0.930 (R 0.120 -> 0.933). "
              "PRIOR NOTE, kept for the record: Partial match only: V4.2's regex does not check 'please'/'thank you' at all (per its own "
              "docstring) -- it only catches the ok/yeah/roger-that colloquial family, which happens to "
              "overlap with 2 of the 9 'USE OF PROWORDS' sub-variables above, not with this variable's "
              "'please/thank you' scope. Mapped loosely; expect weak recall on this variable specifically."),

    dict(key="completeness",               group="COMPLETENESS OF COMMUNICATION", subtype=None,
         label="Completeness of communication", rule_id=None,
         note="Evaluated at the whole-exchange level in the corpus (explicitly stated in GENERAL sheet "
              "guideline #16), not per-turn. The current engine only ever looks at one utterance at a "
              "time, so this variable is structurally out of scope until exchange-level analysis exists."),

    dict(key="use_of_out",                 group="USE OF OUT", subtype=None,
         label="Use of OUT", rule_id=None,
         note="Same caveat as USE OF OVER: V5.1 only fires on the joint phrase 'OVER AND OUT', not on "
              "presence/absence of OUT on its own. Flagged as unmapped."),
]

# Sanity check
assert len(CORPUS_VARIABLES) == 39, f"expected 39 corpus variables, got {len(CORPUS_VARIABLES)}"

MAPPED = [v for v in CORPUS_VARIABLES if v["rule_id"]]
UNMAPPED = [v for v in CORPUS_VARIABLES if not v["rule_id"]]

# rule_id -> list of corpus variable keys that feed into it (many-to-one)
RULE_TO_CORPUS_KEYS = {}
for v in MAPPED:
    RULE_TO_CORPUS_KEYS.setdefault(v["rule_id"], []).append(v["key"])


def render_markdown_table():
    lines = [
        "# Maritime VHF Corpus Taxonomy -> smcp_checker.py Rule Mapping",
        "",
        f"39 real annotated variables found in `maritime_vhf_corpus_full.xlsx` "
        f"(identical set across all 8 scenario tabs). "
        f"{len(MAPPED)} map to one of the engine's 11 implemented rules; "
        f"{len(UNMAPPED)} have no automatic check today.",
        "",
        "| # | Corpus variable | Sub-type | Maps to | Note |",
        "|---|---|---|---|---|",
    ]
    for i, v in enumerate(CORPUS_VARIABLES, 1):
        rid = v["rule_id"] or "*unmapped*"
        sub = v["subtype"] or ""
        lines.append(f"| {i} | {v['group']} | {sub} | {rid} | {v['note']} |")
    lines.append("")
    lines.append("## Rules and the corpus variables that feed them")
    for rid, keys in sorted(RULE_TO_CORPUS_KEYS.items()):
        lines.append(f"- **{rid}**: {', '.join(keys)}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(render_markdown_table())
