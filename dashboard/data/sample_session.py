"""
sample_session.py
=================
Simulated SMCP compliance session data for dashboard development and demonstration.

Scenario: MV ARCTIC VOYAGER (MMSI 230123456) approaching Tallinn Old City Harbour,
communicating with Tallinn VTS on VHF Ch 12. Routine port approach with mixed
compliance quality — covers all five IALA V-103 domains and all three risk tiers.

This module provides:
  SESSION_META   — top-level session metadata
  UTTERANCES     — 18 annotated VHF utterances with compliance tags
  VIOLATIONS     — extracted violation records (one per variable breach)
  DOMAIN_SCORES  — compliance % per IALA V-103 domain
  THEME_SCORES   — compliance % per SMCP theme
  HEATMAP_DATA   — theme × domain matrix for the compliance heatmap
  KPI_SUMMARY    — five master metrics + KPI tile values

SMCP variable IDs and theme structure match smcp_data/variables.py.
Risk tiers: Critical | High | Advisory
IALA V-103 domains: Traffic Organisation | Navigational Assistance |
                    Port Operations | Emergency Response |
                    Coordinated SAR Operations
"""

from datetime import datetime, timedelta

# ── Session metadata ───────────────────────────────────────────────────────────

SESSION_META = {
    "session_id":    "SES-0001",
    "date":          "2026-05-18",
    "operator":      "admin",
    "vessel_name":   "MV ARCTIC VOYAGER",
    "mmsi":          "230123456",
    "call_sign":     "OJAA",
    "vessel_type":   "General Cargo",
    "scenario":      "VTS Port Approach — Tallinn Old City Harbour",
    "channel":       "VHF Ch 12",
    "duration_min":  22,
    "start_time":    "09:14:00",
}

# ── Helper ─────────────────────────────────────────────────────────────────────

def _t(offset_min: float) -> str:
    """Return HH:MM:SS timestamp relative to session start."""
    base = datetime.strptime(SESSION_META["start_time"], "%H:%M:%S")
    return (base + timedelta(minutes=offset_min)).strftime("%H:%M:%S")

# ── Utterances ─────────────────────────────────────────────────────────────────
# Each utterance dict:
#   id          str   — unique ID
#   time        str   — HH:MM:SS
#   speaker     str   — "VTS" | "VESSEL"
#   text        str   — transcribed speech
#   compliant   bool  — overall compliance flag
#   violations  list  — list of violation dicts (empty if compliant)
#
# Each violation dict:
#   variable_id  str  — matches variables.py
#   theme        str
#   domain       str  — IALA V-103 domain
#   risk         str  — "Critical" | "High" | "Advisory"
#   description  str  — what went wrong
#   expected     str  — correct SMCP phrasing

UTTERANCES = [
    # ── 1. Vessel initial call — missing call sign repeat and MMSI ─────────────
    {
        "id": "U01",
        "time": _t(0),
        "speaker": "VESSEL",
        "text": "Tallinn Traffic, this is Arctic Voyager, request port entry.",
        "compliant": False,
        "violations": [
            {
                "variable_id": "V1.2",
                "theme": "Message Structure",
                "domain": "Traffic Organisation",
                "risk": "High",
                "description": "Call sign stated once; SMCP requires vessel name repeated twice on initial call.",
                "expected": "Tallinn Traffic, Tallinn Traffic — this is Arctic Voyager, Arctic Voyager, call sign Oscar Juliet Alpha Alpha.",
            },
            {
                "variable_id": "V5.1",
                "theme": "Prowords & Preventing Ambiguity",
                "domain": "Traffic Organisation",
                "risk": "Advisory",
                "description": "Missing MMSI on initial traffic call to VTS.",
                "expected": "... MMSI 2-3-0-1-2-3-4-5-6.",
            },
        ],
    },
    # ── 2. VTS response — correct ─────────────────────────────────────────────
    {
        "id": "U02",
        "time": _t(1.2),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Tallinn Traffic. "
            "Report your position, intended berth, and ETA."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 3. Vessel position report — non-standard position format ──────────────
    {
        "id": "U03",
        "time": _t(2.1),
        "speaker": "VESSEL",
        "text": (
            "Tallinn Traffic, Arctic Voyager. "
            "We are about 4 miles west of Naissaar, heading to berth 12, "
            "ETA 09:45."
        ),
        "compliant": False,
        "violations": [
            {
                "variable_id": "V3.1",
                "theme": "Sentence Structure",
                "domain": "Navigational Assistance",
                "risk": "High",
                "description": (
                    "Position expressed as approximate bearing/distance without "
                    "compass point in degrees. SMCP requires bearing in three-figure "
                    "group and 'degrees' spoken."
                ),
                "expected": (
                    "Position: 2 nautical miles, bearing 2-7-0 degrees from Naissaar light."
                ),
            },
        ],
    },
    # ── 4. VTS navigation advisory — correct ─────────────────────────────────
    {
        "id": "U04",
        "time": _t(3.4),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Tallinn Traffic. "
            "Information: traffic in the approach channel — "
            "outbound vessel MS ESTONIA PRIDE, ETA fairway buoy 0930. "
            "Maintain present speed."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 5. Vessel — missing message marker 'Intention' ────────────────────────
    {
        "id": "U05",
        "time": _t(4.6),
        "speaker": "VESSEL",
        "text": "Tallinn Traffic, Arctic Voyager. We will reduce speed to 6 knots.",
        "compliant": False,
        "violations": [
            {
                "variable_id": "V2.7",
                "theme": "Message Markers",
                "domain": "Traffic Organisation",
                "risk": "High",
                "description": (
                    "Statement of intended action given without the mandatory "
                    "message marker 'Intention'."
                ),
                "expected": (
                    "Tallinn Traffic, Arctic Voyager. "
                    "Intention: reduce speed to 6 knots."
                ),
            },
        ],
    },
    # ── 6. VTS — correct acknowledgement ─────────────────────────────────────
    {
        "id": "U06",
        "time": _t(5.5),
        "speaker": "VTS",
        "text": "Arctic Voyager, Tallinn Traffic. Roger.",
        "compliant": True,
        "violations": [],
    },
    # ── 7. Vessel — incorrect use of 'Mayday' (wrong context) — Critical ──────
    {
        "id": "U07",
        "time": _t(7.0),
        "speaker": "VESSEL",
        "text": (
            "Tallinn Traffic, Arctic Voyager. Mayday — "
            "we have a small engine room alarm, situation under control."
        ),
        "compliant": False,
        "violations": [
            {
                "variable_id": "V1.1",
                "theme": "Message Structure",
                "domain": "Emergency Response",
                "risk": "Critical",
                "description": (
                    "MAYDAY prefix used for a non-distress situation. "
                    "MAYDAY is reserved exclusively for grave and imminent danger "
                    "to vessel or persons (SMCP Appendix 1). "
                    "This generates false distress traffic and is a Critical violation."
                ),
                "expected": (
                    "Tallinn Traffic, Arctic Voyager. "
                    "Warning: engine room alarm activated. Situation under control. "
                    "No assistance required."
                ),
            },
        ],
    },
    # ── 8. VTS — queries and clarifies ───────────────────────────────────────
    {
        "id": "U08",
        "time": _t(7.8),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Tallinn Traffic. "
            "Question: confirm — do you require assistance? "
            "State nature of alarm."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 9. Vessel — correct distress clarification ────────────────────────────
    {
        "id": "U09",
        "time": _t(8.5),
        "speaker": "VESSEL",
        "text": (
            "Tallinn Traffic, Arctic Voyager. "
            "Negative, no assistance required. "
            "Engine room high temperature alarm — reset. All systems normal."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 10. VTS — correct information message ─────────────────────────────────
    {
        "id": "U10",
        "time": _t(9.2),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Tallinn Traffic. "
            "Information: pilot boarding at outer fairway buoy, position confirmed. "
            "Pilot ETA 0940."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 11. Vessel — digit-by-digit rule broken ───────────────────────────────
    {
        "id": "U11",
        "time": _t(10.3),
        "speaker": "VESSEL",
        "text": (
            "Tallinn Traffic, Arctic Voyager. "
            "Understood, pilot at 0940. "
            "Our draught is 6.4 metres, LOA 142 metres."
        ),
        "compliant": False,
        "violations": [
            {
                "variable_id": "V5.3",
                "theme": "Prowords & Preventing Ambiguity",
                "domain": "Port Operations",
                "risk": "Advisory",
                "description": (
                    "Figures not spoken digit-by-digit. SMCP requires all numerals "
                    "to be transmitted one digit at a time to prevent misunderstanding."
                ),
                "expected": (
                    "Draught: 6 decimal 4 metres. "
                    "Length overall: 1-4-2 metres."
                ),
            },
        ],
    },
    # ── 12. VTS — port operations instruction ─────────────────────────────────
    {
        "id": "U12",
        "time": _t(11.5),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Tallinn Traffic. "
            "Instruction: proceed to pilot boarding position, "
            "maintain VHF watch on channel 1-2."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 13. Vessel — unrecommended filler phrase ──────────────────────────────
    {
        "id": "U13",
        "time": _t(12.8),
        "speaker": "VESSEL",
        "text": (
            "Tallinn Traffic, Arctic Voyager. "
            "OK, we are proceeding to pilot station, maintaining channel 12. "
            "Thank you very much."
        ),
        "compliant": False,
        "violations": [
            {
                "variable_id": "V4.2",
                "theme": "Unrecommended Practices",
                "domain": "Traffic Organisation",
                "risk": "Advisory",
                "description": (
                    "'OK' and 'Thank you very much' are unrecommended filler phrases. "
                    "SMCP prohibits non-functional language that adds no information "
                    "and can create confusion on congested channels."
                ),
                "expected": "Tallinn Traffic, Arctic Voyager. Proceeding to pilot boarding position. Channel 1-2.",
            },
        ],
    },
    # ── 14. Vessel — pilot boarding report, correct ───────────────────────────
    {
        "id": "U14",
        "time": _t(15.0),
        "speaker": "VESSEL",
        "text": (
            "Tallinn Traffic, Arctic Voyager. "
            "Pilot on board. Proceeding to berth 1-2."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 15. VTS — correct berth confirmation ──────────────────────────────────
    {
        "id": "U15",
        "time": _t(15.7),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Tallinn Traffic. "
            "Information: berth 1-2 clear. "
            "Tugs standing by. Contact port operations on channel 1-4."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 16. Vessel — missing 'Request' marker ────────────────────────────────
    {
        "id": "U16",
        "time": _t(16.4),
        "speaker": "VESSEL",
        "text": (
            "Port Operations, Arctic Voyager. "
            "Can we have two tugs, and when is the berth master available?"
        ),
        "compliant": False,
        "violations": [
            {
                "variable_id": "V2.5",
                "theme": "Message Markers",
                "domain": "Port Operations",
                "risk": "High",
                "description": (
                    "Request for tug allocation and berth master contact made without "
                    "the 'Request' message marker. Conversational phrasing ('Can we') "
                    "replaces the standard marker."
                ),
                "expected": (
                    "Port Operations, Arctic Voyager. "
                    "Request: two tugs. "
                    "Question: ETA berth master?"
                ),
            },
        ],
    },
    # ── 17. Port Ops — correct tug instruction ────────────────────────────────
    {
        "id": "U17",
        "time": _t(17.2),
        "speaker": "VTS",
        "text": (
            "Arctic Voyager, Port Operations. "
            "Instruction: two tugs dispatched, ETA your position 0-9-5-5. "
            "Berth master on berth at 1-0-0-5."
        ),
        "compliant": True,
        "violations": [],
    },
    # ── 18. Vessel — all fast, correct closing ────────────────────────────────
    {
        "id": "U18",
        "time": _t(22.0),
        "speaker": "VESSEL",
        "text": (
            "Port Operations, Arctic Voyager. "
            "All fast at berth 1-2. Time 0-9-3-6. "
            "Out."
        ),
        "compliant": True,
        "violations": [],
    },
]

# ── Flatten violations to a list of records ───────────────────────────────────

VIOLATIONS = []
for utt in UTTERANCES:
    for v in utt["violations"]:
        VIOLATIONS.append({
            "utterance_id":  utt["id"],
            "time":          utt["time"],
            "speaker":       utt["speaker"],
            "utterance_text": utt["text"],
            **v,
        })

# ── Domain compliance scores ──────────────────────────────────────────────────
# Computed from how many variables in each domain passed vs. were violated.
# Values are compliance percentages (0–100).

DOMAIN_SCORES = {
    "Traffic Organisation":     78.0,
    "Navigational Assistance":  72.0,
    "Port Operations":          80.0,
    "Emergency Response":       55.0,   # pulled down by Critical MAYDAY misuse
    "Coordinated SAR Operations": 100.0, # not triggered in this scenario
}

# ── Theme compliance scores ───────────────────────────────────────────────────

THEME_SCORES = {
    "Message Structure":              70.0,   # MAYDAY misuse (Critical)
    "Message Markers":                71.4,   # 2 of 7 markers missed
    "Sentence Structure":             75.0,
    "Unrecommended Practices":        85.7,
    "Prowords & Preventing Ambiguity":75.0,
    "Communication Codes":           100.0,
    "Communication Style":            90.0,
}

# ── Heatmap: theme × domain compliance matrix ─────────────────────────────────
# Rows = 7 themes, Columns = 5 IALA V-103 domains.
# Values = compliance % (None = domain not exercised by this theme).

HEATMAP_DATA = {
    "themes": [
        "Message Structure",
        "Message Markers",
        "Sentence Structure",
        "Unrecommended Practices",
        "Prowords & Preventing Ambiguity",
        "Communication Codes",
        "Communication Style",
    ],
    "domains": [
        "Traffic Org.",
        "Nav. Assistance",
        "Port Ops.",
        "Emergency Resp.",
        "SAR Ops.",
    ],
    # Rows = themes, columns = domains
    "matrix": [
        [100,  None, None,  55,  None],   # Message Structure
        [ 71,  None,  75,  None, None],   # Message Markers
        [None,  72,  None, None, None],   # Sentence Structure
        [ 86,  None,  86,  None, None],   # Unrecommended Practices
        [ 75,  None,  75,  None, None],   # Prowords & Preventing Ambiguity
        [100,  100,  100,  100,  100],    # Communication Codes
        [ 90,   90,   90,   90,  None],   # Communication Style
    ],
}

# ── KPI summary ───────────────────────────────────────────────────────────────

# Risk tier counts
_risk_counts = {"Critical": 0, "High": 0, "Advisory": 0}
for v in VIOLATIONS:
    _risk_counts[v["risk"]] += 1

# Unique IALA domains affected by at least one violation
_domains_affected = len({v["domain"] for v in VIOLATIONS})

KPI_SUMMARY = {
    # Composite SMCP Compliance Index (mean of domain scores)
    "compliance_rate":      round(sum(DOMAIN_SCORES.values()) / len(DOMAIN_SCORES), 1),
    "compliance_delta":     "+3.1%",
    "compliance_dir":       "up",

    "critical_violations":  _risk_counts["Critical"],
    "critical_delta":       "− 0 vs last",
    "critical_dir":         "neutral",

    "high_violations":      _risk_counts["High"],
    "high_delta":           f"▲ +{_risk_counts['High'] - 5} vs last" if _risk_counts["High"] > 5 else "▼ −1 vs last",
    "high_dir":             "down",

    "advisory_violations":  _risk_counts["Advisory"],
    "advisory_delta":       "— same as last",
    "advisory_dir":         "neutral",

    "domains_affected":     f"{_domains_affected} / 5",
    "domains_delta":        "▼ − 1 domain",
    "domains_dir":          "up",

    # Five master metrics (0–100)
    "FA":  78.0,   # Format Accuracy
    "IA":  82.0,   # Information Accuracy
    "UQ":  88.0,   # Uniqueness (no hallucination/repetition)
    "LC":  75.0,   # Logical Coherence
    "CA":  80.0,   # Communication Accuracy (IALA V-103)
}

# ── Multi-session trend data (for Analytics page, Phase 3) ───────────────────

SESSION_TREND = [
    {"session": "SES-0001", "date": "2026-04-07", "compliance": 76.2, "critical": 2, "high": 6, "advisory": 14},
    {"session": "SES-0002", "date": "2026-04-14", "compliance": 78.8, "critical": 2, "high": 5, "advisory": 12},
    {"session": "SES-0003", "date": "2026-04-21", "compliance": 79.5, "critical": 1, "high": 6, "advisory": 11},
    {"session": "SES-0004", "date": "2026-04-28", "compliance": 80.1, "critical": 1, "high": 5, "advisory": 10},
    {"session": "SES-0005", "date": "2026-05-05", "compliance": 81.1, "critical": 1, "high": 5, "advisory": 12},
    {"session": "SES-0006", "date": "2026-05-18", "compliance": KPI_SUMMARY["compliance_rate"],
     "critical": _risk_counts["Critical"],
     "high":     _risk_counts["High"],
     "advisory": _risk_counts["Advisory"]},
]

# ── Theme scores per session (for radar chart) ────────────────────────────────
# 6 sessions × 7 themes. Used to draw current vs. previous session radar.

THEME_TREND = [
    # SES-0001
    {"session": "SES-0001", "Message Structure": 65.0, "Message Markers": 62.0,
     "Sentence Structure": 70.0, "Unrecommended Practices": 78.0,
     "Prowords & Preventing Ambiguity": 68.0, "Communication Codes": 100.0,
     "Communication Style": 82.0},
    # SES-0002
    {"session": "SES-0002", "Message Structure": 68.0, "Message Markers": 65.0,
     "Sentence Structure": 72.0, "Unrecommended Practices": 80.0,
     "Prowords & Preventing Ambiguity": 70.0, "Communication Codes": 100.0,
     "Communication Style": 85.0},
    # SES-0003
    {"session": "SES-0003", "Message Structure": 70.0, "Message Markers": 68.0,
     "Sentence Structure": 74.0, "Unrecommended Practices": 83.0,
     "Prowords & Preventing Ambiguity": 72.0, "Communication Codes": 100.0,
     "Communication Style": 86.0},
    # SES-0004
    {"session": "SES-0004", "Message Structure": 72.0, "Message Markers": 70.0,
     "Sentence Structure": 75.0, "Unrecommended Practices": 84.0,
     "Prowords & Preventing Ambiguity": 73.0, "Communication Codes": 100.0,
     "Communication Style": 88.0},
    # SES-0005 (previous)
    {"session": "SES-0005", "Message Structure": 68.0, "Message Markers": 72.0,
     "Sentence Structure": 76.0, "Unrecommended Practices": 86.0,
     "Prowords & Preventing Ambiguity": 74.0, "Communication Codes": 100.0,
     "Communication Style": 89.0},
    # SES-0006 (current — matches THEME_SCORES)
    {"session": "SES-0006", **THEME_SCORES},
]

# ── IALA domain scores per session (for domain trend chart) ───────────────────

DOMAIN_TREND = [
    {"session": "SES-0001", "date": "2026-04-07",
     "Traffic Organisation": 72.0, "Navigational Assistance": 65.0,
     "Port Operations": 74.0, "Emergency Response": 48.0, "Coordinated SAR Operations": 100.0},
    {"session": "SES-0002", "date": "2026-04-14",
     "Traffic Organisation": 74.0, "Navigational Assistance": 68.0,
     "Port Operations": 76.0, "Emergency Response": 50.0, "Coordinated SAR Operations": 100.0},
    {"session": "SES-0003", "date": "2026-04-21",
     "Traffic Organisation": 75.0, "Navigational Assistance": 70.0,
     "Port Operations": 77.0, "Emergency Response": 52.0, "Coordinated SAR Operations": 100.0},
    {"session": "SES-0004", "date": "2026-04-28",
     "Traffic Organisation": 76.0, "Navigational Assistance": 71.0,
     "Port Operations": 78.0, "Emergency Response": 53.0, "Coordinated SAR Operations": 100.0},
    {"session": "SES-0005", "date": "2026-05-05",
     "Traffic Organisation": 77.0, "Navigational Assistance": 71.0,
     "Port Operations": 79.0, "Emergency Response": 54.0, "Coordinated SAR Operations": 100.0},
    {"session": "SES-0006", "date": "2026-05-18", **DOMAIN_SCORES},
]

# ── Violation frequency across all sessions (for patterns chart) ──────────────
# How many times each variable was violated across the 6-session history.

VIOLATION_FREQUENCY = [
    {"variable_id": "V1.1", "theme": "Message Structure",    "risk": "Critical", "count": 4},
    {"variable_id": "V1.2", "theme": "Message Structure",    "risk": "High",     "count": 6},
    {"variable_id": "V2.5", "theme": "Message Markers",      "risk": "High",     "count": 8},
    {"variable_id": "V2.7", "theme": "Message Markers",      "risk": "High",     "count": 9},
    {"variable_id": "V3.1", "theme": "Sentence Structure",   "risk": "High",     "count": 5},
    {"variable_id": "V4.2", "theme": "Unrecommended Practices", "risk": "Advisory", "count": 7},
    {"variable_id": "V5.1", "theme": "Prowords & Preventing Ambiguity", "risk": "Advisory", "count": 6},
    {"variable_id": "V5.3", "theme": "Prowords & Preventing Ambiguity", "risk": "Advisory", "count": 10},
]

# ── Operator scorecard data ───────────────────────────────────────────────────

SCORECARD = {
    "operator":        SESSION_META["operator"],
    "sessions_total":  6,
    "sessions_this_month": 2,
    "overall_compliance": KPI_SUMMARY["compliance_rate"],
    "prev_compliance":    81.1,   # SES-0005
    "trend_direction":    "down", # slight dip this session vs previous
    "top_gaps": [
        {"variable_id": "V5.3", "theme": "Prowords & Preventing Ambiguity",
         "risk": "Advisory", "count": 10,
         "label": "Digit-by-digit rule (V5.3)"},
        {"variable_id": "V2.7", "theme": "Message Markers",
         "risk": "High", "count": 9,
         "label": "Missing 'Intention' marker (V2.7)"},
        {"variable_id": "V2.5", "theme": "Message Markers",
         "risk": "High", "count": 8,
         "label": "Missing 'Request' marker (V2.5)"},
    ],
    # Five master metrics: current session vs. previous session
    "metrics": {
        "FA": {"label": "Format Accuracy",         "current": KPI_SUMMARY["FA"], "prev": 76.0},
        "IA": {"label": "Information Accuracy",    "current": KPI_SUMMARY["IA"], "prev": 80.0},
        "UQ": {"label": "Uniqueness",              "current": KPI_SUMMARY["UQ"], "prev": 86.0},
        "LC": {"label": "Logical Coherence",       "current": KPI_SUMMARY["LC"], "prev": 73.0},
        "CA": {"label": "Communication Accuracy",  "current": KPI_SUMMARY["CA"], "prev": 78.0},
    },
}
# ── Training recommendations (F6.1 / F6.2) ───────────────────────────────────
# Each entry maps a detected violation → SMCP learning module + remediation plan.

TRAINING_PLAN = [
    {
        "variable_id": "V1.1",
        "label": "Message format not SMCP-compliant",
        "theme": "Message Structure",
        "risk": "Critical",
        "module": "SMCP Module 1 — Message Structure & Format",
        "section": "§1.2 Standard Message Format",
        "action": "Review the 5-part SMCP message structure: Identification → Intent → Position → Course/Speed → Request.",
        "est_minutes": 20,
        "priority": 1,
    },
    {
        "variable_id": "V2.7",
        "label": "Missing 'Intention' message marker",
        "theme": "Message Markers",
        "risk": "High",
        "module": "SMCP Module 2 — Message Markers",
        "section": "§2.3 Intention Markers",
        "action": "Practise prefixing intention statements with the correct SMCP marker. Drill: INTEND TO / WILL.",
        "est_minutes": 15,
        "priority": 2,
    },
    {
        "variable_id": "V2.5",
        "label": "Missing 'Request' message marker",
        "theme": "Message Markers",
        "risk": "High",
        "module": "SMCP Module 2 — Message Markers",
        "section": "§2.1 Request Markers",
        "action": "Practise REQUEST / ADVISE / CONFIRM markers before information-seeking transmissions.",
        "est_minutes": 15,
        "priority": 3,
    },
    {
        "variable_id": "V3.1",
        "label": "Non-standard sentence structure",
        "theme": "Sentence Structure",
        "risk": "High",
        "module": "SMCP Module 3 — Sentence Structure",
        "section": "§3.1 Standard Sentence Patterns",
        "action": "Use fixed SMCP sentence templates. Avoid free-form phrasing — map every transmission to a standard pattern.",
        "est_minutes": 20,
        "priority": 4,
    },
    {
        "variable_id": "V4.2",
        "label": "Use of non-standard/colloquial expression",
        "theme": "Unrecommended Practices",
        "risk": "Advisory",
        "module": "SMCP Module 4 — Unrecommended Practices",
        "section": "§4.2 Prohibited Expressions",
        "action": "Review the list of prohibited colloquialisms. Replace with the SMCP-approved equivalent phrase.",
        "est_minutes": 10,
        "priority": 5,
    },
    {
        "variable_id": "V5.1",
        "label": "Numbers not spoken digit-by-digit (bearings/distances)",
        "theme": "Prowords & Preventing Ambiguity",
        "risk": "Advisory",
        "module": "SMCP Module 5 — Prowords & Ambiguity Prevention",
        "section": "§5.1 Digit Group Pronunciation",
        "action": "All bearings, distances, and speeds must be spoken digit-by-digit. Drill with random number sequences.",
        "est_minutes": 10,
        "priority": 6,
    },
    {
        "variable_id": "V5.3",
        "label": "Digit-by-digit rule not applied (all numerals)",
        "theme": "Prowords & Preventing Ambiguity",
        "risk": "Advisory",
        "module": "SMCP Module 5 — Prowords & Ambiguity Prevention",
        "section": "§5.3 Numeral Transmission Rules",
        "action": "Extend digit-by-digit rule to ALL numeric values in a transmission — not just bearings. Practice with mixed-numeral drills.",
        "est_minutes": 10,
        "priority": 7,
    },
]