"""
SMCP Compliance Taxonomy
========================
Defines the complete set of compliance themes, variables, and IALA operational
domains used throughout the SMCP Compliance Dashboard. Each variable maps to a
theme and domain, and carries a risk tier that drives severity scoring and
training prioritisation.

Source reference: IMO Standard Marine Communication Phrases (2001 edition),
IALA VHF Communication Guidelines.

KNOWN DEBT (flagged 2026-07-11, fix deferred): the 37 VARIABLES below (MAYDAY/
PAN-PAN/SECURITE distress-call structure, V1.1-V7.x) are disconnected from the
project's canonical reference. As of this date, `WP4.4 Activity guidelines
FINAL.docx.md` (Annex 7.1) is the single main-reference variable list -- 36
risk aspects across 7 themes (state addressee, message markers, sentence
structure, unrecommended practices, prowords, communication codes, communication
style) -- and this file's content does not match it. Worse, the IDs here
(V1.1, V2.1, V4.2, ...) collide with the *different* real rule IDs used in
`smcp_checker.py` / `corpus_mapping.py` for unrelated concepts -- a defect
also documented in `corpus_mapping.py`. Do not read THEMES/VARIABLES below as
authoritative; see `Variable_Coverage_Tracker.md` for the correct 36-item list.
This file needs a deliberate rebuild (not a count edit) to actually reflect
WP4.4's content -- tracked as a follow-up, not done in this pass.
"""

# ── IALA Operational Domains ───────────────────────────────────────────────────

IALA_DOMAINS = [
    "Traffic Organisation",
    "Navigational Assistance",
    "Port Operations",
    "Emergency Response",
    "Coordinated SAR Operations",
]

# ── Compliance Themes ──────────────────────────────────────────────────────────

THEMES = [
    {
        "id": 1,
        "name": "Message Structure",
        "variable_count": 5,
        "color": "#26a7df",
    },
    {
        "id": 2,
        "name": "Message Markers",
        "variable_count": 7,
        "color": "#2ecc71",
    },
    {
        "id": 3,
        "name": "Sentence Structure",
        "variable_count": 4,
        "color": "#9b59b6",
    },
    {
        "id": 4,
        "name": "Unrecommended Practices",
        "variable_count": 7,
        "color": "#e74c3c",
    },
    {
        "id": 5,
        "name": "Prowords & Preventing Ambiguity",
        "variable_count": 8,
        "color": "#f39c12",
    },
    {
        "id": 6,
        "name": "Communication Codes",
        "variable_count": 2,
        "color": "#1abc9c",
    },
    {
        "id": 7,
        "name": "Communication Style",
        "variable_count": 4,
        "color": "#e67e22",
    },
]

# ── Compliance Variables ───────────────────────────────────────────────────────

VARIABLES = [
    # ── Theme 1: Message Structure ─────────────────────────────────────────────
    {
        "id": "V1.1",
        "theme_id": 1,
        "name": "MAYDAY Call Structure",
        "description": (
            "Checks whether the distress call follows the complete nine-element "
            "MAYDAY structure as specified by SMCP Appendix 1."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Emergency Response",
    },
    {
        "id": "V1.2",
        "theme_id": 1,
        "name": "PAN-PAN Call Structure",
        "description": (
            "Checks whether urgency calls include all required elements: signal, "
            "vessel identity, position, nature of urgency, and assistance required."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Emergency Response",
    },
    {
        "id": "V1.3",
        "theme_id": 1,
        "name": "Securité Call Structure",
        "description": (
            "Verifies that safety messages contain the SECURITE signal, vessel "
            "name, and a clear description of the navigational hazard being broadcast."
        ),
        "risk_tier": "High",
        "iala_domain": "Navigational Assistance",
    },
    {
        "id": "V1.4",
        "theme_id": 1,
        "name": "Distress Relay Structure",
        "description": (
            "Checks that distress relay transmissions reproduce the original MAYDAY "
            "message in full before appending the relay station's own information."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Coordinated SAR Operations",
    },
    {
        "id": "V1.5",
        "theme_id": 1,
        "name": "Message Closing Convention",
        "description": (
            "Checks whether transmissions end with the correct proword (OVER or OUT) "
            "appropriate to whether a reply is expected from the receiving station."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    # ── Theme 2: Message Markers ───────────────────────────────────────────────
    {
        "id": "V2.1",
        "theme_id": 2,
        "name": "MAYDAY Signal Identification",
        "description": (
            "Checks that the spoken word MAYDAY is transmitted three times as the "
            "opening signal of a distress call, with no substitution or omission."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Emergency Response",
    },
    {
        "id": "V2.2",
        "theme_id": 2,
        "name": "PAN-PAN Signal Identification",
        "description": (
            "Checks that PAN-PAN is spoken three times at the opening of an urgency "
            "message to correctly identify the signal class to all receiving stations."
        ),
        "risk_tier": "High",
        "iala_domain": "Emergency Response",
    },
    {
        "id": "V2.3",
        "theme_id": 2,
        "name": "Securité Signal Identification",
        "description": (
            "Checks that SECURITE is spoken three times at the opening of safety "
            "broadcasts covering navigational or meteorological hazards."
        ),
        "risk_tier": "High",
        "iala_domain": "Navigational Assistance",
    },
    {
        "id": "V2.4",
        "theme_id": 2,
        "name": "Urgency Signal Repetition",
        "description": (
            "Verifies that the urgency or distress signal is repeated exactly three "
            "times without variation in pronunciation, spacing, or word order."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Emergency Response",
    },
    {
        "id": "V2.5",
        "theme_id": 2,
        "name": "Position Report Marker",
        "description": (
            "Checks that position report transmissions include the correct opening "
            "marker to distinguish them clearly from other traffic on the channel."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V2.6",
        "theme_id": 2,
        "name": "Traffic Message Marker",
        "description": (
            "Verifies that routine traffic messages are preceded by appropriate "
            "markers that identify the message category to the receiving station."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V2.7",
        "theme_id": 2,
        "name": "Calling Channel Declaration",
        "description": (
            "Checks that channel change requests include explicit mention of the "
            "working channel being moved to, preventing vessels from losing contact."
        ),
        "risk_tier": "High",
        "iala_domain": "Port Operations",
    },
    # ── Theme 3: Sentence Structure ────────────────────────────────────────────
    {
        "id": "V3.1",
        "theme_id": 3,
        "name": "Predicate Completeness",
        "description": (
            "Detects transmissions where the main predicate is omitted, leaving the "
            "intended action or state ambiguous to the receiving station."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V3.2",
        "theme_id": 3,
        "name": "Standard Phrase Substitution",
        "description": (
            "Identifies instances where non-standard constructions replace published "
            "SMCP standard phrases, increasing the risk of misinterpretation."
        ),
        "risk_tier": "High",
        "iala_domain": "Navigational Assistance",
    },
    {
        "id": "V3.3",
        "theme_id": 3,
        "name": "Tense Consistency",
        "description": (
            "Checks that a single grammatical tense is maintained throughout a "
            "transmission rather than mixing present, past, and future constructions."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V3.4",
        "theme_id": 3,
        "name": "Numerical Expression Format",
        "description": (
            "Verifies that numbers are expressed digit-by-digit as required by SMCP, "
            "particularly for position coordinates, bearings, and course values."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Traffic Organisation",
    },
    # ── Theme 4: Unrecommended Practices ──────────────────────────────────────
    {
        "id": "V4.1",
        "theme_id": 4,
        "name": "Superfluous Transmission Content",
        "description": (
            "Flags transmissions containing filler phrases or courtesies that add "
            "length without conveying operationally relevant information."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V4.2",
        "theme_id": 4,
        "name": "Colloquial and Informal Language",
        "description": (
            "Detects non-technical, colloquial, or slang expressions that deviate "
            "from SMCP's plain English standard and may cause miscommunication."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V4.3",
        "theme_id": 4,
        "name": "Unnecessary Message Repetition",
        "description": (
            "Identifies unprompted full-message repeats that are not required by "
            "SMCP protocol and may unnecessarily congest the working channel."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V4.4",
        "theme_id": 4,
        "name": "Non-Standard Phrasing",
        "description": (
            "Checks for invented or organisation-specific phrases not published in "
            "the SMCP reference, which risk misunderstanding across language barriers."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V4.5",
        "theme_id": 4,
        "name": "Incorrect Call Sign Usage",
        "description": (
            "Verifies that vessel call signs conform to ITU regulations and that "
            "abbreviated identifiers are not used during initial contact establishment."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V4.6",
        "theme_id": 4,
        "name": "Omission of Vessel Identity",
        "description": (
            "Flags transmissions where the vessel name or call sign is absent, "
            "preventing the receiver from identifying the communicating party."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Emergency Response",
    },
    {
        "id": "V4.7",
        "theme_id": 4,
        "name": "Missing Mandatory Information Element",
        "description": (
            "Detects distress or urgency messages from which one or more IMO-mandated "
            "elements — position, nature of distress, or assistance required — are absent."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Emergency Response",
    },
    # ── Theme 5: Prowords & Preventing Ambiguity ───────────────────────────────
    {
        "id": "V5.1",
        "theme_id": 5,
        "name": "OVER/OUT Confusion",
        "description": (
            "Identifies incorrect substitution of OUT for OVER (or vice versa), "
            "which misrepresents whether a reply is expected from the other station."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V5.2",
        "theme_id": 5,
        "name": "ROGER Misuse",
        "description": (
            "Detects uses of ROGER where WILCO or AFFIRMATIVE would be the correct "
            "SMCP proword, indicating a gap in procedural vocabulary."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V5.3",
        "theme_id": 5,
        "name": "WILCO Misuse",
        "description": (
            "Flags use of WILCO without a preceding instruction, or in contexts "
            "where compliance with an order is not being acknowledged."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V5.4",
        "theme_id": 5,
        "name": "CONFIRM vs AFFIRMATIVE Distinction",
        "description": (
            "Checks that CONFIRM is used to request verification of a fact and "
            "AFFIRMATIVE to state agreement, ensuring the two are not used interchangeably."
        ),
        "risk_tier": "High",
        "iala_domain": "Navigational Assistance",
    },
    {
        "id": "V5.5",
        "theme_id": 5,
        "name": "SAY AGAIN vs REPEAT Distinction",
        "description": (
            "Detects use of the word REPEAT in radio communications, which is "
            "reserved for artillery fire control and must be replaced with SAY AGAIN."
        ),
        "risk_tier": "High",
        "iala_domain": "Traffic Organisation",
    },
    {
        "id": "V5.6",
        "theme_id": 5,
        "name": "CORRECTION Proword Usage",
        "description": (
            "Verifies that the proword CORRECTION is spoken before correcting an "
            "error in a preceding transmission rather than simply restarting the phrase."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Navigational Assistance",
    },
    {
        "id": "V5.7",
        "theme_id": 5,
        "name": "WAIT/STANDBY Distinction",
        "description": (
            "Checks that WAIT is used when a brief pause is needed and STANDBY when "
            "the operator requires a longer setup time before resuming transmission."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V5.8",
        "theme_id": 5,
        "name": "Ambiguous Bearing Expression",
        "description": (
            "Identifies bearings or course values that are expressed without explicit "
            "qualification as true or magnetic, creating navigational ambiguity."
        ),
        "risk_tier": "High",
        "iala_domain": "Navigational Assistance",
    },
    # ── Theme 6: Communication Codes ──────────────────────────────────────────
    {
        "id": "V6.1",
        "theme_id": 6,
        "name": "Working Channel Confirmation",
        "description": (
            "Checks that channel change instructions are acknowledged with the new "
            "working channel number confirmed by both parties before switching."
        ),
        "risk_tier": "High",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V6.2",
        "theme_id": 6,
        "name": "Phonetic Alphabet Compliance",
        "description": (
            "Verifies that the ITU phonetic alphabet is used when spelling out letters "
            "rather than informal or non-standard alphabetic substitutes."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Traffic Organisation",
    },
    # ── Theme 7: Communication Style ──────────────────────────────────────────
    {
        "id": "V7.1",
        "theme_id": 7,
        "name": "Transmission Speed",
        "description": (
            "Assesses whether the operator speaks at a rate suitable for accurate "
            "comprehension, particularly relevant for non-native English speakers."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V7.2",
        "theme_id": 7,
        "name": "Pronunciation Clarity",
        "description": (
            "Detects mispronunciation of SMCP standard words, prowords, or phonetic "
            "alphabet characters that could impede understanding in critical moments."
        ),
        "risk_tier": "High",
        "iala_domain": "Coordinated SAR Operations",
    },
    {
        "id": "V7.3",
        "theme_id": 7,
        "name": "Message Brevity",
        "description": (
            "Checks that transmissions contain no redundant information and conform "
            "to the SMCP principle of brevity in all routine radio communications."
        ),
        "risk_tier": "Advisory",
        "iala_domain": "Port Operations",
    },
    {
        "id": "V7.4",
        "theme_id": 7,
        "name": "Distress Acknowledgement Phrasing",
        "description": (
            "Verifies that acknowledgement of a distress message uses the exact SMCP "
            "formula, including the distressed vessel's name, MAYDAY, and her position."
        ),
        "risk_tier": "Critical",
        "iala_domain": "Coordinated SAR Operations",
    },
]
