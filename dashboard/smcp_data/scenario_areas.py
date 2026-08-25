"""
scenario_areas.py — the thematic areas of the practice scenario corpus
=======================================================================

Single source of truth for the five thematic areas in `scenarios/`, added
2026-08-25 when the Upload page's "Scenario Type" dropdown was aligned to them.

WHY THIS FILE EXISTS
────────────────────
Before this, four separate hand-maintained lists in this codebase all called
themselves some flavour of "theme" or "scenario", and none of them agreed:

  * the Upload "Scenario Type" dropdown  — Port Approach / Traffic Organisation
                                           / SAR Operations / Pilotage /
                                           Emergency Response / General VHF
                                           Practice
  * smcp_data/scenarios.py SCENARIOS     — 3 scripted practice scenarios
  * app.py ALL_DOMAINS                   — the 5 SMCP operational domains
  * gold_loader.py corpus tabs           — the 8 annotated-corpus sheet names

Ice Navigation and Port Movements appeared in NONE of them — the strings did
not occur anywhere in the Python at all — so sessions from those two areas had
to be filed under "General VHF Practice" and became unfilterable.

Rather than add a fifth list to drift against the other four, the areas are
defined once here, keyed by the exact `scenarios/` directory name. Anything
that needs to name an area imports from here.

WHAT THIS IS NOT
────────────────
This is the OPERATIONAL TOPIC of an exchange (what the conversation is about).
It is a different axis from the seven SMCP rule THEMES in checker.py
(Message Structure, Message Markers, Sentence Structure, …), which describe
what a rule inspects. The engine scores against those; it never looks at the
area, so adding or renaming an area here cannot change anyone's compliance
result. Keep the two straight — the naming collision between "theme" the rule
category and "theme" the scenario topic is a long-standing source of confusion
in this repo.
"""

# Ordered to match the scenario numbering in scenarios/ (SC001 → SC105), so
# the dropdown reads in the same order as the corpus on disk.
SCENARIO_AREAS = [
    # (scenarios/ directory name,                     display label)
    ("Entering_VTS_Area_and_Pilot_Boarding_Position",
     "Entering VTS Area and Pilot Boarding Position"),   # SC001–SC021
    ("Pilotage",
     "Pilotage"),                                        # SC022–SC042
    ("Pilot_Exemption_and_Leaving_Port",
     "Pilot Exemption and Leaving Port"),                # SC043–SC063
    ("Ice_Navigation",
     "Ice Navigation"),                                  # SC064–SC084
    ("Port_Movements",
     "Port Movements"),                                  # SC085–SC105
]

# What the dropdown renders.
SCENARIO_AREA_LABELS = [label for _slug, label in SCENARIO_AREAS]

# Directory name → display label, for code that walks scenarios/ on disk.
SLUG_TO_LABEL = dict(SCENARIO_AREAS)

# Display label → directory name, for turning a stored session tag back into a
# path. Stored sessions predating 2026-08-25 carry labels from the old dropdown
# (e.g. "General VHF Practice") that map to nothing here — look up with .get()
# and treat a miss as "unknown area", never as an error.
LABEL_TO_SLUG = {label: slug for slug, label in SCENARIO_AREAS}
