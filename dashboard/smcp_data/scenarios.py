"""
SMCP Practice Scenario Library
───────────────────────────────
Each scenario is a dict with:
  id          – unique key
  title       – display name
  description – short context shown to the user before starting
  role_oow    – label shown when user plays OOW/vessel side
  role_vts    – label shown when user plays VTS/station side
  exchanges   – ordered list of exchange dicts

Each exchange dict:
  speaker     – who speaks THIS turn: "OOW" or "VTS"
  prompt      – the scripted text spoken by the OTHER side
                (shown to the user as the incoming call)
  hint        – short coaching tip shown before the user responds
  rules       – list of SMCP variable IDs the user's response should satisfy
                (used to focus the immediate feedback display)

The user plays the role opposite to `speaker`.
When speaker == "OOW" the VTS player sees this as an incoming OOW call
and must respond as VTS; and vice versa.
"""

SCENARIOS: list[dict] = [

    # ═══════════════════════════════════════════════════════════════════
    # 1.  PORT APPROACH
    # ═══════════════════════════════════════════════════════════════════
    {
        "id": "port_approach",
        "title": "Port Approach",
        "description": (
            "A vessel is approaching Tallinn Port. The OOW initiates contact "
            "with Tallinn VTS, reports position and intentions, and requests "
            "permission to enter the fairway. Practice proper THIS IS "
            "identification, QUESTION / INTENTION markers, and number pronunciation."
        ),
        "role_oow": "OOW (MV Baltic Star)",
        "role_vts": "Tallinn VTS",
        "exchanges": [
            {
                "speaker": "OOW",
                "prompt": "Tallinn Radio, Tallinn Radio, Tallinn Radio. This is Baltic Star, Baltic Star, Baltic Star. Over.",
                "hint": "Respond as VTS: acknowledge the call using THIS IS, name your station and the vessel. Use QUESTION to ask for their ETA and position.",
                "rules": ["V1.1", "V1.2", "V2.1"],
            },
            {
                "speaker": "VTS",
                "prompt": "Baltic Star, this is Tallinn Radio. QUESTION: What is your present position and ETA to the pilot boarding ground? Over.",
                "hint": "Report your position and ETA. State your ETA as individual digits. Use ANSWER marker. End with OVER.",
                "rules": ["V2.5", "V5.3", "V1.1"],
            },
            {
                "speaker": "OOW",
                "prompt": "Tallinn Radio, this is Baltic Star. ANSWER: Our position is five miles south-west of Naissaar Island. ETA to pilot boarding ground is zero-niner-three-zero UTC. Draught six-point-two metres. Over.",
                "hint": "Acknowledge the report and advise them to maintain the designated traffic lane. Use INFORMATION marker. End with OVER.",
                "rules": ["V1.1", "V2.5", "V5.3"],
            },
            {
                "speaker": "VTS",
                "prompt": "Baltic Star, this is Tallinn Radio. INFORMATION: Maintain the south-bound traffic lane. Report when abeam Naissaar North buoy. Over.",
                "hint": "Acknowledge using WILCO or RECEIVED, confirm you will report at the waypoint. State your vessel name. End with OVER.",
                "rules": ["V1.1", "V2.5"],
            },
            {
                "speaker": "OOW",
                "prompt": "Tallinn Radio, this is Baltic Star. WILCO. Will report abeam Naissaar North buoy. Out.",
                "hint": "VTS acknowledges. Issue any final instruction or traffic information. Use INFORMATION or WARNING marker if applicable. End with OUT.",
                "rules": ["V1.1", "V2.5"],
            },
            {
                "speaker": "OOW",
                "prompt": "Tallinn Radio, this is Baltic Star. Abeam Naissaar North buoy. Request permission to enter the fairway. Over.",
                "hint": "Grant or defer permission. Use INTENTION or INFORMATION marker. Specify any speed restriction using digits. End with OVER.",
                "rules": ["V1.1", "V2.5", "V2.7", "V5.3"],
            },
            {
                "speaker": "VTS",
                "prompt": "Baltic Star, this is Tallinn Radio. INTENTION: You are cleared to enter the fairway. Proceed at not more than eight knots. Report when at pilot boarding ground. Over.",
                "hint": "Acknowledge clearance, confirm speed and intention to report. Use WILCO. End with OVER.",
                "rules": ["V1.1", "V2.5", "V2.7", "V5.3"],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════
    # 2.  SAR OPERATIONS — DISTRESS
    # ═══════════════════════════════════════════════════════════════════
    {
        "id": "sar_operations",
        "title": "SAR Operations — Distress",
        "description": (
            "A vessel transmits a MAYDAY call after an engine room fire. "
            "MRCC Tallinn coordinates the response. Practice MAYDAY "
            "structure, position reporting, and SAR coordination phrases."
        ),
        "role_oow": "OOW (MV Saaremaa)",
        "role_vts": "MRCC Tallinn",
        "exchanges": [
            {
                "speaker": "OOW",
                "prompt": "MAYDAY MAYDAY MAYDAY. This is Saaremaa, Saaremaa, Saaremaa. MAYDAY Saaremaa. Position five-nine degrees two-four minutes north, two-four degrees three-zero minutes east. Engine room fire. Require immediate assistance. Five persons on board. Over.",
                "hint": "Respond as MRCC: acknowledge the MAYDAY using proper format — MAYDAY, vessel name, THIS IS, your station name. Confirm you received and request any missing information (e.g. nature of fire, abandoning ship?).",
                "rules": ["V1.1", "V2.5"],
            },
            {
                "speaker": "VTS",
                "prompt": "MAYDAY. Saaremaa, this is MRCC Tallinn. Received MAYDAY. QUESTION: Is the fire under control? Are you in danger of sinking? Over.",
                "hint": "Report fire status. Use ANSWER marker. State whether you are abandoning ship. Give any updates on casualties. End with OVER.",
                "rules": ["V1.1", "V2.1", "V2.5"],
            },
            {
                "speaker": "OOW",
                "prompt": "MRCC Tallinn, this is Saaremaa. ANSWER: Fire is not under control. Engine room flooding. We are preparing to abandon ship. No casualties at this time. Over.",
                "hint": "Acknowledge. Confirm SAR resources dispatched. Use INFORMATION marker. Give ETA of nearest asset if known. Instruct vessel to keep watching on Channel 16. End with OVER.",
                "rules": ["V1.1", "V2.5", "V5.3"],
            },
            {
                "speaker": "VTS",
                "prompt": "Saaremaa, this is MRCC Tallinn. INFORMATION: Coast guard vessel Kindral is proceeding to your position. ETA approximately four-five minutes. INSTRUCTION: Deploy life-rafts. Maintain watch on Channel one-six. Over.",
                "hint": "Acknowledge all instructions. Confirm life-raft deployment. State number of persons in life-rafts. Use WILCO. End with OVER.",
                "rules": ["V1.1", "V2.5", "V5.3"],
            },
            {
                "speaker": "OOW",
                "prompt": "MRCC Tallinn, this is Saaremaa. WILCO. Three life-rafts deployed. All five persons clear of vessel. We are in life-rafts approximately one cable north of vessel. Over.",
                "hint": "MRCC acknowledges position of survivors. Advise on SAR aircraft or vessel progress. Use INFORMATION. End with OVER.",
                "rules": ["V1.1", "V2.5"],
            },
            {
                "speaker": "VTS",
                "prompt": "Saaremaa, this is MRCC Tallinn. INFORMATION: Search and rescue helicopter is airborne. ETA one-zero minutes. Activate your EPIRB and personal locator beacons. Over.",
                "hint": "Confirm EPIRB activation and that you understand helicopter is inbound. Use WILCO or RECEIVED. End with OVER.",
                "rules": ["V1.1", "V2.5"],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════
    # 3.  TRAFFIC ORGANISATION — TSS CROSSING
    # ═══════════════════════════════════════════════════════════════════
    {
        "id": "traffic_organisation",
        "title": "Traffic Organisation — TSS Crossing",
        "description": (
            "A vessel needs to cross a Traffic Separation Scheme. "
            "VTS manages conflicting traffic and provides routing instructions. "
            "Practice reporting waypoints, receiving WARNINGS, and confirming intentions."
        ),
        "role_oow": "OOW (MV Nordic Crown)",
        "role_vts": "Helsinki VTS",
        "exchanges": [
            {
                "speaker": "OOW",
                "prompt": "Helsinki VTS, Helsinki VTS. This is Nordic Crown, Nordic Crown. Over.",
                "hint": "Acknowledge as VTS. Use THIS IS. Ask for vessel's intentions and position using QUESTION marker. End with OVER.",
                "rules": ["V1.1", "V1.2", "V2.1"],
            },
            {
                "speaker": "VTS",
                "prompt": "Nordic Crown, this is Helsinki VTS. QUESTION: What are your intentions and present position? Over.",
                "hint": "Report your position and intention to cross the TSS. Give your heading and speed. Use ANSWER marker. State numbers digit by digit. End with OVER.",
                "rules": ["V1.1", "V2.5", "V5.3"],
            },
            {
                "speaker": "OOW",
                "prompt": "Helsinki VTS, this is Nordic Crown. ANSWER: Position three miles west of Harmaja light. Intend to cross the traffic separation scheme on heading zero-eight-five. Speed one-two knots. Over.",
                "hint": "Warn the vessel of conflicting traffic. Use WARNING marker. Give the conflicting vessel name/type and its heading. End with OVER.",
                "rules": ["V1.1", "V2.5", "V5.3"],
            },
            {
                "speaker": "VTS",
                "prompt": "Nordic Crown, this is Helsinki VTS. WARNING: Conflicting traffic. Tanker vessel Aurelia is westbound in the separation zone, distance two miles east of your position, speed one-four knots. QUESTION: Can you delay your crossing by one-zero minutes? Over.",
                "hint": "Respond to the warning. Use CONFIRM or ANSWER marker. State whether you can delay. If yes, give your new intended crossing time. End with OVER.",
                "rules": ["V1.1", "V2.5", "V5.3"],
            },
            {
                "speaker": "OOW",
                "prompt": "Helsinki VTS, this is Nordic Crown. CONFIRM: We can delay crossing by one-zero minutes. Will commence crossing at zero-eight-four-five UTC. Over.",
                "hint": "Acknowledge. Advise when it is safe to cross. Use INFORMATION or INTENTION marker. Remind vessel to cross at right angles. End with OVER.",
                "rules": ["V1.1", "V2.5", "V2.7"],
            },
            {
                "speaker": "VTS",
                "prompt": "Nordic Crown, this is Helsinki VTS. INFORMATION: Aurelia will be clear of the crossing area at zero-eight-four-zero UTC. INTENTION: You are cleared to commence crossing at zero-eight-four-five. Cross at right angles to the traffic flow. Over.",
                "hint": "Acknowledge clearance. Confirm crossing heading and time. Use WILCO. End with OVER.",
                "rules": ["V1.1", "V2.5", "V2.7"],
            },
            {
                "speaker": "OOW",
                "prompt": "Helsinki VTS, this is Nordic Crown. WILCO. Commencing crossing at zero-eight-four-five on heading zero-eight-five. Will report when clear of traffic separation zone. Over.",
                "hint": "Acknowledge the report. Advise on any further traffic. Use INFORMATION or just acknowledge with RECEIVED. End with OUT.",
                "rules": ["V1.1", "V2.5"],
            },
        ],
    },
]

# Quick lookup by id
SCENARIO_MAP: dict[str, dict] = {s["id"]: s for s in SCENARIOS}
