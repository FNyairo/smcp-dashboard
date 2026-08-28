"""
data_model.py — the SINGLE source of truth for the graph engine's types.

2026-08-28. Fix 1 of 5 from the Phase 2 review. Previously `Data Model.py` and
`ExchangeSegmenter.py` each declared their own `Turn`, `Exchange` and
`SpeakerRole`, and the declarations had drifted apart:

    field             data model              segmenter
    message_marker    Optional[MessageMarker] Optional[str]
    timestamp         datetime                int

Because the engine gates every exchange rule on
`previous_turn.message_marker != MessageMarker.INSTRUCTION`, and the segmenter
supplied the plain string "INSTRUCTION", that comparison was never equal and
EVERY marker-gated node returned [] on every input — silently, because a
no-op node and a compliant turn produce identical output.

Two deliberate choices here stop that whole class of bug returning:

1. `MessageMarker` and `SpeakerRole` subclass `str`. A str-mixin enum compares
   equal to its own value in BOTH directions, so `MessageMarker.INSTRUCTION ==
   "INSTRUCTION"` is True. Engine code can keep comparing against enum members,
   the pre-processor and the test-suite can keep using plain strings, and
   neither has to know about the other.

2. `Turn.__post_init__` coerces whatever it is handed into the canonical type —
   a raw marker string becomes the enum member, an unknown marker becomes None
   rather than a silent mismatch. Construction is the one place every Turn
   passes through, so it is the one place worth normalising.

`timestamp` accepts int or datetime: the segmenter emits sequence numbers, the
dashboard emits real timestamps, and nothing in the rule set does date
arithmetic — only ordering, which both support.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class SpeakerRole(str, Enum):
    VTS = "vts"
    VESSEL = "vessel"
    PILOT = "pilot"
    OTHER = "other"
    UNKNOWN = "unknown"


class MessageMarker(str, Enum):
    INFORMATION = "INFORMATION"
    ADVICE = "ADVICE"
    WARNING = "WARNING"
    INSTRUCTION = "INSTRUCTION"
    QUESTION = "QUESTION"
    ANSWER = "ANSWER"
    REQUEST = "REQUEST"
    INTENTION = "INTENTION"


class RiskTier(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    ADVISORY = "advisory"


class RuleType(str, Enum):
    LEXICAL = "lexical"       # Regex on the current turn only
    EXCHANGE = "exchange"     # Needs the preceding turn(s)
    SEMANTIC = "semantic"     # Needs meaning; NLP or LLM
    AUDIO = "audio"           # Needs the audio signal
    MANUAL = "manual"         # Human judgement required


class RuleCategory(str, Enum):
    MESSAGE_STRUCTURE = "message_structure"
    MESSAGE_MARKERS = "message_markers"
    SENTENCE_STRUCTURE = "sentence_structure"
    UNRECOMMENDED = "unrecommended"
    PROWORDS = "prowords"
    COMMUNICATION_CODES = "communication_codes"
    COMMUNICATION_STYLE = "communication_style"


@dataclass
class Turn:
    """A single turn in a VHF exchange."""
    id: int
    exchange_id: int
    speaker_id: str
    speaker_role: SpeakerRole
    content: str
    timestamp: Union[int, datetime] = 0
    is_opening_turn: bool = False
    is_closing_turn: bool = False
    is_response_to: Optional[int] = None
    message_marker: Optional[MessageMarker] = None
    contains_question: bool = False
    word_count: int = 0
    has_readback: bool = False

    def __post_init__(self):
        # Normalise the marker at the one point every Turn passes through.
        # An unrecognised string becomes None rather than a value that silently
        # fails every `== MessageMarker.X` comparison downstream.
        if isinstance(self.message_marker, str) and not isinstance(self.message_marker, MessageMarker):
            try:
                self.message_marker = MessageMarker(self.message_marker.upper())
            except ValueError:
                self.message_marker = None
        if isinstance(self.speaker_role, str) and not isinstance(self.speaker_role, SpeakerRole):
            try:
                self.speaker_role = SpeakerRole(self.speaker_role.lower())
            except ValueError:
                self.speaker_role = SpeakerRole.UNKNOWN
        # Callers may pass word_count explicitly (the test-suite does); only
        # derive it when they have not.
        if not self.word_count:
            self.word_count = len(self.content.split())


@dataclass
class Exchange:
    """A complete VHF exchange — from the opening call to OUT."""
    id: int
    turns: List[Turn] = field(default_factory=list)
    is_complete: bool = False
    initiated_by: Optional[SpeakerRole] = None

    @property
    def opening_turn(self) -> Optional[Turn]:
        return self.turns[0] if self.turns else None

    @property
    def closing_turn(self) -> Optional[Turn]:
        return self.turns[-1] if self.turns else None

    def get_previous_turn(self, current_turn: Turn) -> Optional[Turn]:
        """The turn immediately before `current_turn` in this exchange.

        Matched on identity, not equality. `list.index()` uses `__eq__`, which
        a dataclass generates as a field-by-field comparison — so two turns with
        the same speaker and content (common in VHF: "Received. Out." appears
        many times) would resolve to the FIRST match rather than this one, and
        the rule would be handed the wrong preceding turn.
        """
        for idx, t in enumerate(self.turns):
            if t is current_turn:
                return self.turns[idx - 1] if idx > 0 else None
        return None


@dataclass
class Session:
    """A complete VHF session — all exchanges."""
    id: str
    exchanges: List[Exchange] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_exchange_by_turn(self, turn: Turn) -> Optional[Exchange]:
        for exchange in self.exchanges:
            if any(t is turn for t in exchange.turns):
                return exchange
        return None

    def get_previous_turn(self, turn: Turn) -> Optional[Turn]:
        exchange = self.get_exchange_by_turn(turn)
        return exchange.get_previous_turn(turn) if exchange else None


@dataclass
class Violation:
    """A detected rule violation."""
    rule_id: str
    variable_name: str
    turn_id: int
    turn_content: str
    risk_tier: RiskTier
    expected_text: str
    actual_text: str
    confidence: float                 # 0.0 – 1.0
    rule_type: RuleType
    category: RuleCategory
    violation_type: str               # "omission" | "commission"
    preceding_turn_id: Optional[int] = None
    recommendation: Optional[str] = None
