"""
graph_engine.py — Phase 2 rule graph (37 nodes).

2026-08-28. Repairs applied to the uploaded engine, in the agreed order:
  1. Data model unified — types now come from smcp_analysis.data_model.
  2. Segmentation moved onto OVER/OUT prowords (see preprocessor).
  3. Eight inverted rules flipped to `omission` + applicability guards.
  4. Read-back comparison is ORDERED, not set-based.
  5. extract_action() understands digit words, not just digits.
Rule bodies are otherwise as authored.
"""

import asyncio
import re
import time
from abc import ABC, abstractmethod
from typing import Callable, Dict, List, Optional, Tuple

from smcp_analysis.data_model import (
    Exchange, MessageMarker, RiskTier, RuleCategory, RuleType,
    Session, SpeakerRole, Turn, Violation,
)

class RuleNode(ABC):
    """Base class for all rule nodes in the graph"""
    
    def __init__(self, rule_id: str, variable_name: str, risk_tier: RiskTier, 
                 rule_type: RuleType, category: RuleCategory):
        self.rule_id = rule_id
        self.variable_name = variable_name
        self.risk_tier = risk_tier
        self.rule_type = rule_type
        self.category = category
    
    @abstractmethod
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        """Evaluate this rule against a turn and session"""
        pass


# ============================================================================
# NODE 1: LEXICAL RULES (Current Turn Only)
# ============================================================================

class LexicalRuleNode(RuleNode):
    """A rule that checks only the current turn using regex/lexical patterns"""
    
    def __init__(self, rule_id: str, variable_name: str, risk_tier: RiskTier,
                 category: RuleCategory, pattern: str, expected_text: str,
                 violation_type: str = "commission",
                 applies_if: Optional[Callable[[Turn, Session], bool]] = None):
        super().__init__(rule_id, variable_name, risk_tier, RuleType.LEXICAL, category)
        self.pattern = re.compile(pattern, re.IGNORECASE)
        self.expected_text = expected_text
        self.violation_type = violation_type
        # 2026-08-28 FIX 3. An `omission` rule with no guard flags EVERY turn
        # that lacks the pattern — "QUESTION." missing from a statement is not
        # a violation. `applies_if` answers "is this rule even in scope for
        # this turn?" and must pass before absence is treated as a fault.
        # None = always applicable (correct for the `commission` rules, where
        # the presence of the pattern is itself the violation).
        self.applies_if = applies_if
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        violations = []

        if self.applies_if is not None and not self.applies_if(turn, session):
            return violations

        if self.violation_type == "commission":
            # Flag if pattern is PRESENT (shouldn't be)
            if self.pattern.search(turn.content):
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=self.risk_tier,
                    expected_text=self.expected_text,
                    actual_text=extract_matched(turn.content, self.pattern),
                    confidence=0.95,
                    rule_type=RuleType.LEXICAL,
                    category=self.category,
                    violation_type="commission",
                    recommendation=f"Replace with {self.expected_text}"
                ))
        else:
            # Flag if pattern is ABSENT (should be present)
            if not self.pattern.search(turn.content):
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=self.risk_tier,
                    expected_text=self.expected_text,
                    actual_text=f"Missing: {self.expected_text}",
                    confidence=0.90,
                    rule_type=RuleType.LEXICAL,
                    category=self.category,
                    violation_type="omission",
                    recommendation=f"Add {self.expected_text}"
                ))
        
        return violations



# ============================================================================
# APPLICABILITY GUARDS  (2026-08-28, FIX 3)
# ----------------------------------------------------------------------------
# R5, R6, R8, R9, R10, R11, R27 and R30 were built as LexicalRuleNode without
# `violation_type`, so they defaulted to "commission" and fired when the marker
# was CORRECTLY PRESENT — the test-suite caught this ("Proper QUESTION marker
# should not be flagged", assert 1 == 0). They are now "omission" rules, which
# makes a guard mandatory: without one, every statement would be flagged for
# lacking QUESTION.
#
# The guards are deliberately CONSERVATIVE. A missed violation is a gap; a
# false positive on correct SMCP teaches a cadet the wrong lesson and erodes
# trust in the whole tool. Where a speech act cannot be identified lexically
# with confidence, the rule stays silent and the variable is carried as
# needing the semantic layer, rather than guessed at.
# ============================================================================

_QUESTION_WORDS = re.compile(
    r"\b(what|where|when|why|who|whom|which|how|is|are|do|does|did|can|could|"
    r"will|would|shall|should|have|has)\b", re.IGNORECASE)

# 2026-12-24: "dangerous goods" / "dangerous cargo" is a routine cargo question,
# not a hazard being announced.
_HAZARD_TERMS = re.compile(
    r"\b(shallow|shoal|danger|dangerous(?!\s+(?:goods|cargo(?:es)?|substances?)\b)|hazard|obstruction|obstacle|collision|"
    r"aground|grounding|wreck|sunken|submerged|drifting|adrift|fire|explosion|"
    r"leak|spillage|restricted|prohibited|unsafe|risk|emergency|distress)\b",
    re.IGNORECASE)

_REQUEST_TERMS = re.compile(
    r"\b(request|permission|require|provide|send|supply|arrange|assist)\b",
    re.IGNORECASE)

_MARKER_ANY = re.compile(
    r"\b(INFORMATION|ADVICE|WARNING|INSTRUCTION|QUESTION|ANSWER|REQUEST|INTENTION)\b")


def _is_question_turn(turn: Turn, session: Session) -> bool:
    """R5 scope: does this turn actually ask something?"""
    if turn.contains_question or "?" in turn.content:
        return True
    first = turn.content.strip().split()
    return bool(first) and bool(_QUESTION_WORDS.match(first[0]))


def _is_answer_turn(turn: Turn, session: Session) -> bool:
    """R6 scope: is this a reply to a question?  Needs the preceding turn."""
    prev = session.get_previous_turn(turn)
    if prev is None:
        return False
    if prev.message_marker == MessageMarker.QUESTION or prev.contains_question:
        return turn.speaker_id != prev.speaker_id
    return False


def _is_warning_turn(turn: Turn, session: Session) -> bool:
    """R11 scope: does this turn communicate a hazard?"""
    if _MARKER_ANY.search(turn.content.upper()) and "WARNING" not in turn.content.upper():
        return False          # already carries a different, deliberate marker
    if _in_own_distress(turn, session):
        return False
    return bool(_HAZARD_TERMS.search(turn.content))


_DISTRESS_CALL = re.compile(r"\b(?:mayday|pan[\s-]?pan)\b", re.IGNORECASE)


def _in_own_distress(turn: Turn, session: Session) -> bool:
    """Has this speaker called MAYDAY or PAN-PAN, here or earlier?

    2026-12-24: "MAYDAY ... I am on fire" is the SMCP distress format. It has its
    own proword; WARNING is for telling OTHERS about a hazard. A station passing
    someone else's hazard on, without having called itself, is still in scope."""
    for exchange in session.exchanges:
        for t in exchange.turns:
            if t.speaker_id == turn.speaker_id and _DISTRESS_CALL.search(t.content):
                return True
            if t is turn:
                return False
    return False


def _is_request_turn(turn: Turn, session: Session) -> bool:
    """R10 scope: is this asking for a service or permission?"""
    if _MARKER_ANY.search(turn.content.upper()) and "REQUEST" not in turn.content.upper():
        return False
    return bool(_REQUEST_TERMS.search(turn.content))


# 2026-12-25: any contraction, straight or curly apostrophe. "won't" is R17's.
# "'s" only after words where it can stand for "is"/"has", never a possessive.
_CONTRACTIONS = (r"\b(?:(?!won)[a-z]+n['’]t|[a-z]+['’](?:re|ve|ll|m|d)|"
                 r"(?:it|that|what|there|here|who|where|when|how|he|she|let)['’]s)\b")


# 2026-12-25: subject matter of a VTS information service: pilot arrangements,
# traffic, limits, aids to navigation, berths, weather. Written against the
# human codes of the even-numbered corpus exchanges and checked once on the odd ones
# (see versions/agreement-*.json). It reads topics, not intent.
_INFORMATION_TOPIC = re.compile(r"""
    \bpilot(?:age)?\b[^?]{0,40}\b(?:confirmed|arrival|on\ arrivals?|boarding\ time|ordered|underway|available)\b
  | \bpilot\b[^.?]{0,20}\b(?:at\ )?\d{3,4}\b
  | \b(?:half\ an\ hour|(?:30|three\ zero|thirty)\ minutes|three\ hours|\w+\ hours?)\b[^?]{0,40}\bbefore\b
  | \b(?:traffic|speed\ limit|buoy|berth\ (?:is|will)|ice|visibility|wind|depth|dredging|construction
        |missing|drifting|not\ lit)\b
""", re.IGNORECASE | re.VERBOSE)


def _is_information_turn(turn: Turn, session: Session) -> bool:
    """R9 scope: a VTS station passing on navigational information. Vessels'
    reports are not judged: there are no human codes to check that against."""
    return turn.speaker_role == SpeakerRole.VTS and bool(_INFORMATION_TOPIC.search(turn.content))


# On trial (2.3.0), never scored: advice that is worded as advice. "Anchor
# further north" alone cannot be told from an instruction and is not caught.
_ADVICE_WORDING = re.compile(
    r"\b(?:(?:I|we)\s+(?:\w+\s+)?(?:recommend|advise|suggest)|(?:it is|it['’]s|would be)?\s*better to|"
    r"you should|recommended|is advisable|you are advised)\b", re.IGNORECASE)


def _is_advice_turn(turn: Turn, session: Session) -> bool:
    return "?" not in turn.content and bool(_ADVICE_WORDING.search(turn.content))


def _never(turn: Turn, session: Session) -> bool:
    """Guard for variables that cannot be scoped lexically.

    Some aspects are defined by INTENT, not by any surface form.
    Rather than ship a guess, such a node stays inert and is reported as
    requiring the semantic layer. Registered, measurable, and honest about
    returning nothing — as opposed to the previous behaviour, which flagged
    every correctly-marked turn.
    """
    return False


_ACKNOWLEDGES = re.compile(
    r"\b(?:received|understood|copied|copy|roger|ok|okay|noted|got it|all right|alright|"
    r"wilco|very well)\b", re.IGNORECASE)


def _is_bare_acknowledgement(turn: Turn, session: Session) -> bool:
    """R30 scope: a message acknowledged with no read-back content behind it.

    2026-12-25: the turn must acknowledge something. "Thank you.", "Yes." or a
    bare "67." answering a question were counted before, only for being short."""
    if not _ACKNOWLEDGES.search(turn.content):
        return False
    stripped = re.sub(r"\b(received|over|out)\b|[.,]", " ", turn.content, flags=re.IGNORECASE)
    return len(stripped.split()) < 3


# ============================================================================
# NODE 2: EXCHANGE RULES (Needs Preceding Turn)
# ============================================================================

class ExchangeRuleNode(RuleNode):
    """A rule that checks the current turn against the preceding turn(s)"""
    
    def __init__(self, rule_id: str, variable_name: str, risk_tier: RiskTier,
                 category: RuleCategory):
        super().__init__(rule_id, variable_name, risk_tier, RuleType.EXCHANGE, category)
    
    @abstractmethod
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        """Evaluate with access to the preceding turn"""
        pass
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        # Get the preceding turn from the session
        previous_turn = session.get_previous_turn(turn)
        return await self.evaluate_with_context(turn, previous_turn, session)


class ReadBackInstructionNode(ExchangeRuleNode):
    """Check if a vessel provided proper readback for an instruction"""
    
    def __init__(self):
        super().__init__(
            rule_id="R23",
            variable_name="Read back instructions",
            risk_tier=RiskTier.CRITICAL,
            category=RuleCategory.PROWORDS
        )
        self.readback_pattern = re.compile(r"(?:received|roger|copy|wilco|understood)", re.IGNORECASE)
        self.instruction_verification = re.compile(r"(?:will|shall|i\s*(?:will|am going to|'ll))", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Only check vessel turns that respond to an instruction
        if turn.speaker_role != SpeakerRole.VESSEL:
            return violations
        
        if not previous_turn:
            return violations
        
        # Check if previous turn contained an INSTRUCTION marker
        if previous_turn.message_marker != MessageMarker.INSTRUCTION:
            return violations
        
        # Now check if this turn contains a proper readback
        has_proper_readback = (
            self.readback_pattern.search(turn.content) or
            self.instruction_verification.search(turn.content)
        )
        
        # Did the vessel actually repeat the instruction's content?
        # 2026-08-28, FIX 4: numbers are compared as an ORDERED sequence.
        # The previous set-intersection test passed a transposed heading
        # ("one eight zero" read back as "zero eight one") because the two
        # share an identical word set.
        numbers_match = numeric_readback_matches(previous_turn.content, turn.content)

        instruction_keywords = extract_keywords(previous_turn.content)
        readback_keywords = extract_keywords(turn.content)
        content_matches = len(set(instruction_keywords) & set(readback_keywords)) > 0

        # Also check for bare "Received" without content
        content_word_count = len(turn.content.split())

        if not has_proper_readback or not content_matches or not numbers_match or content_word_count < 3:
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.CRITICAL,
                expected_text=f"Received. I will {extract_action(previous_turn.content)}",
                actual_text=turn.content,
                confidence=0.88,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                preceding_turn_id=previous_turn.id,
                recommendation="Provide a full readback of the instruction: 'Received. I will [action].'"
            ))
        
        return violations


class ReadBackAdviceNode(ExchangeRuleNode):
    """Check if a vessel read back advice (recommended, not mandatory)"""
    
    def __init__(self):
        super().__init__(
            rule_id="R24",
            variable_name="Read back advice",
            risk_tier=RiskTier.HIGH,
            category=RuleCategory.PROWORDS
        )
        self.readback_pattern = re.compile(r"(?:received|okay|yes|affirmative|understood)", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        if turn.speaker_role != SpeakerRole.VESSEL or not previous_turn:
            return violations
        
        if previous_turn.message_marker != MessageMarker.ADVICE:
            return violations
        
        # Check if there's ANY acknowledgement
        has_acknowledgement = self.readback_pattern.search(turn.content) or len(turn.content.split()) > 1
        
        if not has_acknowledgement:
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.HIGH,
                expected_text=f"Received. I will {extract_action(previous_turn.content)}",
                actual_text=turn.content,
                confidence=0.85,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                preceding_turn_id=previous_turn.id,
                recommendation="Acknowledge advice and confirm understanding."
            ))
        
        return violations


class SayAgainNode(ExchangeRuleNode):
    """Check if 'SAY AGAIN' is used correctly"""
    
    def __init__(self):
        super().__init__(
            rule_id="R26",
            variable_name="Say again",
            risk_tier=RiskTier.HIGH,
            category=RuleCategory.PROWORDS
        )
        self.say_again_pattern = re.compile(r"say\s+again", re.IGNORECASE)
        # 2026-08-28: the alternation missed the plainest form of the error —
        # a bare imperative "Repeat your last instruction." SMCP reserves
        # REPEAT for a speaker re-sending their OWN content; asking the other
        # station to repeat is SAY AGAIN. Detect REPEAT used as an imperative
        # directed at the other station.
        self.informal_patterns = re.compile(
            r"(?:can\s+you\s+repeat|could\s+you\s+repeat|please\s+repeat"
            r"|repeat\s+that|repeat\s+your|repeat\s+the\s+last|repeat\s+last"
            r"|^\s*repeat\b(?!\s*[.:]?\s*$)"
            r"|come\s+again|what's\s+that|say\s+that\s+again)",
            re.IGNORECASE
        )
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Check if this is a request for repetition
        is_repetition_request = self.informal_patterns.search(turn.content)
        
        if is_repetition_request:
            # Check if the speaker used correct "SAY AGAIN"
            if not self.say_again_pattern.search(turn.content):
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.HIGH,
                    expected_text="SAY AGAIN. [your message]",
                    actual_text=turn.content,
                    confidence=0.95,
                    rule_type=RuleType.EXCHANGE,
                    category=self.category,
                    violation_type="commission",
                    preceding_turn_id=previous_turn.id if previous_turn else None,
                    recommendation="Use 'SAY AGAIN' when requesting repetition of the other station's message."
                ))
        
        return violations


class RepeatNode(ExchangeRuleNode):
    """Check if 'REPEAT' is used correctly (speaker repeating own content)"""
    
    def __init__(self):
        super().__init__(
            rule_id="R25",
            variable_name="Repeat",
            risk_tier=RiskTier.ADVISORY,
            category=RuleCategory.PROWORDS
        )
        self.repeat_pattern = re.compile(r"(?:^|\s)REPEAT\s+", re.IGNORECASE)
        self.say_again_pattern = re.compile(r"say\s+again", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Check if this turn has "REPEAT"
        has_repeat = self.repeat_pattern.search(turn.content)
        
        if not has_repeat:
            return violations
        
        # Check if "REPEAT" is being used to request repetition from other station
        # (should be "SAY AGAIN" instead)
        if "?" in turn.content or self.say_again_pattern.search(turn.content):
            # This looks like a request for repetition—should be SAY AGAIN
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text="SAY AGAIN. [your message]",
                actual_text=turn.content,
                confidence=0.90,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="commission",
                preceding_turn_id=previous_turn.id if previous_turn else None,
                recommendation="When requesting the other station to repeat, use 'SAY AGAIN'."
            ))
        
        # Check if "REPEAT" is being used by the speaker for their own content
        # If the same speaker repeated content from an earlier turn, it's valid
        if previous_turn and turn.speaker_id == previous_turn.speaker_id:
            # Speaker is repeating their own content—valid
            # But check if they're doing it correctly
            if "REPEAT" not in turn.content.upper():
                # Missing the REPEAT proword
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.ADVISORY,
                    expected_text="REPEAT. [important content]",
                    actual_text=turn.content,
                    confidence=0.85,
                    rule_type=RuleType.EXCHANGE,
                    category=self.category,
                    violation_type="omission",
                    preceding_turn_id=previous_turn.id,
                    recommendation="When emphasizing important content, use 'REPEAT' before repeating."
                ))
        
        return violations


class UnderstoodNode(ExchangeRuleNode):
    """Check if bare 'Understood' is used as a substitute for readback"""
    
    def __init__(self):
        super().__init__(
            rule_id="R28",
            variable_name="Understood",
            risk_tier=RiskTier.HIGH,
            category=RuleCategory.PROWORDS
        )
        # 2026-08-28: anchored pattern had no allowance for trailing
        # punctuation, so the literal turn "Understood." never matched and the
        # rule could not fire on the exact string it exists to catch.
        self.understood_pattern = re.compile(r"^\s*understood\s*[.!,]?\s*$", re.IGNORECASE)
        self.readback_pattern = re.compile(r"received\s+.*will|shall|am going to", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Only check if this is a response to an instruction or advice
        if not previous_turn:
            return violations
        
        # 2026-08-28: the gate required an INSTRUCTION or ADVICE marker on the
        # preceding turn, so a bare "Understood." answering an unmarked
        # question slipped through. Bare acknowledgement is inadequate against
        # anything that expects a substantive reply, marked or not.
        _expects_reply = (
            previous_turn.message_marker in (
                MessageMarker.INSTRUCTION, MessageMarker.ADVICE,
                MessageMarker.REQUEST, MessageMarker.QUESTION,
            )
            or previous_turn.contains_question
            or "?" in previous_turn.content
        )
        if not _expects_reply:
            return violations
        
        # Check if the response is just "Understood"
        if self.understood_pattern.match(turn.content.strip()):
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.HIGH,
                expected_text="Received. I will [action]." if previous_turn.message_marker == MessageMarker.INSTRUCTION else "Received. I will consider [advice].",
                actual_text=turn.content,
                confidence=0.92,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                preceding_turn_id=previous_turn.id,
                recommendation="Replace 'Understood' with a proper readback of the content."
            ))
        
        return violations


class StandByNode(ExchangeRuleNode):
    """Check if a 'Stand by' is followed by the promised information"""
    
    def __init__(self):
        super().__init__(
            rule_id="R29",
            variable_name="Stand by",
            risk_tier=RiskTier.ADVISORY,
            category=RuleCategory.PROWORDS
        )
        self.standby_pattern = re.compile(r"stand\s*by", re.IGNORECASE)
        self.followup_patterns = re.compile(r"(?:in\s+(\d+)\s+minutes|at\s+\d{1,2}:\d{2}|call\s+you\s+back)", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Check if this turn has "Stand by"
        has_standby = self.standby_pattern.search(turn.content)
        
        if not has_standby:
            return violations
        
        # Check if a time interval was provided
        has_time = self.followup_patterns.search(turn.content)
        
        # Check if the follow-up occurred in subsequent turns
        exchange = session.get_exchange_by_turn(turn)
        if exchange:
            turn_idx = exchange.turns.index(turn)
            subsequent_turns = exchange.turns[turn_idx + 1:]
            followup_occurred = False
            
            # Check if the station that said "Stand by" called back
            for next_turn in subsequent_turns:
                if next_turn.speaker_id == turn.speaker_id:
                    followup_occurred = True
                    break
        
        if not has_time:
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text="Stand by. I will call you at [time] / in [X] minutes.",
                actual_text=turn.content,
                confidence=0.85,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                recommendation="When saying 'Stand by', specify when you will call back."
            ))
        
        if not followup_occurred:
            violations.append(Violation(
                rule_id=f"{self.rule_id}_followup",
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text=f"Follow-up call was expected after 'Stand by'",
                actual_text="No follow-up call detected",
                confidence=0.80,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                recommendation="Follow up after saying 'Stand by'—the other station is waiting."
            ))
        
        return violations


class CompletenessNode(ExchangeRuleNode):
    """Check if a message is complete (all required elements present)"""
    
    def __init__(self):
        super().__init__(
            rule_id="R36",
            variable_name="Completeness",
            risk_tier=RiskTier.ADVISORY,
            category=RuleCategory.COMMUNICATION_STYLE
        )
        self.addressee_pattern = re.compile(r"^[A-Z]+\s+[A-Z]+,?|^[A-Z]+\s+[A-Z]+\s+[A-Z]+", re.IGNORECASE)
        self.this_is_pattern = re.compile(r"this\s+is", re.IGNORECASE)
        self.marker_pattern = re.compile(
            r"(?:INFORMATION|ADVICE|WARNING|INSTRUCTION|QUESTION|ANSWER|REQUEST|INTENTION)",
            re.IGNORECASE
        )
        self.procedure_pattern = re.compile(r"(?:OVER|OUT)", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        missing_elements = []
        
        # Check if it's an opening turn
        if turn.is_opening_turn:
            # Should have addressee
            if not self.addressee_pattern.search(turn.content):
                missing_elements.append("Addressee")
            
            # Should have "This is"
            if not self.this_is_pattern.search(turn.content):
                missing_elements.append("This is")
        
        # Check for message marker (if applicable)
        # (This is a heuristic—not all messages need markers)
        if len(turn.content.split()) > 5:  # Longer messages likely need markers
            if not self.marker_pattern.search(turn.content):
                # Check if the previous turn had a marker that was being responded to
                if previous_turn and previous_turn.message_marker:
                    pass  # Response to a marker doesn't need its own marker
                else:
                    missing_elements.append("Message marker")
        
        # Check for OVER/OUT
        if turn.is_closing_turn:
            if not self.procedure_pattern.search(turn.content):
                missing_elements.append("OVER/OUT")
        
        # Check for response to question
        if previous_turn and previous_turn.message_marker == MessageMarker.QUESTION:
            # Should have ANSWER marker or at least respond
            if not self.marker_pattern.search(turn.content) and len(turn.content.split()) > 2:
                missing_elements.append("ANSWER marker")
        
        if missing_elements:
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text=f"Complete message with: {', '.join(missing_elements)}",
                actual_text=turn.content,
                confidence=0.80,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                recommendation=f"Add missing elements: {', '.join(missing_elements)}"
            ))
        
        return violations


# ============================================================================
# NODE 3: GRAPH ORCHESTRATOR
# ============================================================================

class GraphEngine:
    """The main graph orchestrator that runs all nodes in parallel"""
    
    def __init__(self, over_every_handover: bool = True):
        self.over_every_handover = over_every_handover
        self.nodes: Dict[str, RuleNode] = {}
        self._register_all_nodes()
    
    def _register_all_nodes(self):
        """Register all 36 rule nodes"""
        
        # THEME 1: Message Structure (4 rules)
        self.nodes["R1"] = StateAddresseeNode()
        self.nodes["R2"] = ThisIsNode()
        self.nodes["R3"] = OverNode(self.over_every_handover)
        self.nodes["R4"] = OutNode()
        
        # THEME 2: Message Markers (8 rules including INTENTION)
        self.nodes["R5"] = LexicalRuleNode(
            "R5", "Question", RiskTier.HIGH,
            RuleCategory.MESSAGE_MARKERS,
            r"(?:^|\s)QUESTION\b", "QUESTION. [question content]",
            violation_type="omission", applies_if=_is_question_turn
        )
        self.nodes["R6"] = LexicalRuleNode(
            "R6", "Answer", RiskTier.HIGH,
            RuleCategory.MESSAGE_MARKERS,
            r"(?:^|\s)ANSWER\b", "ANSWER. [answer content]",
            violation_type="omission", applies_if=_is_answer_turn
        )
        self.nodes["R7"] = InstructionNode()
        self.nodes["R8"] = LexicalRuleNode(
            "R8", "Advice", RiskTier.HIGH,
            RuleCategory.MESSAGE_MARKERS,
            r"\bADVICE\b", "ADVICE. [recommended action]",
            violation_type="omission", applies_if=_is_advice_turn
        )
        self.nodes["R9"] = LexicalRuleNode(
            "R9", "Information", RiskTier.ADVISORY,
            RuleCategory.MESSAGE_MARKERS,
            r"\bINFORMATION\b", "INFORMATION. [factual information]",
            violation_type="omission", applies_if=_is_information_turn
        )
        self.nodes["R10"] = LexicalRuleNode(
            "R10", "Request", RiskTier.ADVISORY,
            RuleCategory.MESSAGE_MARKERS,
            r"(?:^|\s)REQUEST\b", "REQUEST. [requested action]",
            violation_type="omission", applies_if=_is_request_turn
        )
        self.nodes["R11"] = LexicalRuleNode(
            "R11", "Warning", RiskTier.CRITICAL,
            RuleCategory.MESSAGE_MARKERS,
            r"(?:^|\s)WARNING\b", "WARNING. [danger description]",
            violation_type="omission", applies_if=_is_warning_turn
        )
        # INTENTION - new marker (R37)
        self.nodes["R37"] = IntentionNode()
        
        # THEME 3: Sentence Structure (4 rules)
        self.nodes["R12"] = FullyWordedQuestionsNode()
        self.nodes["R13"] = FullyWordedAnswersNode()
        self.nodes["R14"] = SVONode()
        self.nodes["R15"] = SimpleSentencesNode()
        
        # THEME 4: Unrecommended Practices (7 rules)
        self.nodes["R16"] = ModalVerbsNode()
        self.nodes["R17"] = LexicalRuleNode(
            "R17", "Won't", RiskTier.HIGH,
            RuleCategory.UNRECOMMENDED,
            r"\bwon['’]t\b", "will not"
        )
        self.nodes["R18"] = LexicalRuleNode(
            "R18", "Abbreviated forms", RiskTier.HIGH,
            RuleCategory.UNRECOMMENDED,
            _CONTRACTIONS, "full form"
        )
        self.nodes["R19"] = LexicalRuleNode(
            "R19", "Roger", RiskTier.HIGH,
            RuleCategory.UNRECOMMENDED,
            r"\broger\b", "Received."
        )
        self.nodes["R20"] = LexicalRuleNode(
            "R20", "Copy that", RiskTier.HIGH,
            RuleCategory.UNRECOMMENDED,
            r"\bcopy\s+that\b|\bcopied\b", "Received."
        )
        self.nodes["R21"] = LocalLanguageNode()
        self.nodes["R22"] = FormsOfPolitenessNode()
        
        # THEME 5: Prowords (8 rules)
        self.nodes["R23"] = ReadBackInstructionNode()
        self.nodes["R24"] = ReadBackAdviceNode()
        self.nodes["R25"] = RepeatNode()
        self.nodes["R26"] = SayAgainNode()
        self.nodes["R27"] = LexicalRuleNode(
            "R27", "Read back (requester)", RiskTier.HIGH,
            RuleCategory.PROWORDS,
            r"read\s+back", "Read back [instruction].",
            violation_type="omission", applies_if=_never   # semantic; see _never
        )
        self.nodes["R28"] = UnderstoodNode()
        self.nodes["R29"] = StandByNode()
        self.nodes["R30"] = LexicalRuleNode(
            "R30", "Received", RiskTier.ADVISORY,
            RuleCategory.PROWORDS,
            r"(?:^|\s)RECEIVED\b(?=.*\b(?:will|shall|am|is|are)\b)", "Received. I will [action].",
            violation_type="omission", applies_if=_is_bare_acknowledgement
        )
        
        # THEME 6: Communication Codes (2 rules)
        self.nodes["R31"] = AlphabetNode()
        self.nodes["R32"] = DigitsNode()
        
        # THEME 7: Communication Style (4 rules)
        self.nodes["R33"] = FormalityNode()
        self.nodes["R34"] = PaceNode()
        self.nodes["R35"] = ClarityNode()
        self.nodes["R36"] = CompletenessNode()
    
    async def evaluate_session(self, session: Session, serial: bool = False,
                               timings: Optional[Dict[str, float]] = None) -> Dict[str, List[Violation]]:
        """Run all nodes on all turns.

        `serial` awaits them one by one instead of through asyncio.gather; the
        findings are identical. `timings`, if given, collects seconds per node.
        `errors` in the result lists every check that raised: such a check has
        no outcome, so callers must not count it as passed.
        """
        errors: List[Dict[str, object]] = []
        all_violations: Dict[str, List[Violation]] = {
            "violations": [],
            "escalated": False,
            "errors": errors,
        }
        
        # Collect all tasks
        tasks = []
        for turn in self._all_turns(session):
            for rule_id, node in self.nodes.items():
                tasks.append(self._evaluate_node(node, turn, session, errors, timings))
        
        if serial:
            results = [await task for task in tasks]
        else:
            results = await asyncio.gather(*tasks)
        
        # Collect violations and check for escalation
        critical_violations = []
        for result in results:
            if result:
                for violation in result:
                    all_violations["violations"].append(violation)
                    if violation.risk_tier == RiskTier.CRITICAL:
                        critical_violations.append(violation)
        
        # Conditional escalation
        if critical_violations:
            all_violations["escalated"] = True
            all_violations["critical_violations"] = critical_violations
        
        return all_violations
    
    async def _evaluate_node(self, node: RuleNode, turn: Turn, session: Session,
                             errors: List[Dict[str, object]],
                             timings: Optional[Dict[str, float]] = None) -> List[Violation]:
        """Evaluate a single node; a node that raises is recorded, not hidden."""
        start = time.perf_counter()
        try:
            return await node.evaluate(turn, session)
        except Exception as e:
            errors.append({"rule_id": node.rule_id, "turn_id": turn.id,
                           "error": f"{type(e).__name__}: {e}"})
            return []
        finally:
            if timings is not None:
                timings[node.rule_id] = (timings.get(node.rule_id, 0.0)
                                         + time.perf_counter() - start)
    
    def _all_turns(self, session: Session) -> List[Turn]:
        """Get all turns from all exchanges"""
        turns = []
        for exchange in session.exchanges:
            turns.extend(exchange.turns)
        return turns


# ============================================================================
# NODE: INTENTION (New Marker R37)
# ============================================================================

class IntentionNode(ExchangeRuleNode):
    """Check if INTENTION marker is used correctly (vessels only)"""
    
    def __init__(self):
        super().__init__(
            rule_id="R37",
            variable_name="Intention",
            risk_tier=RiskTier.ADVISORY,
            category=RuleCategory.MESSAGE_MARKERS
        )
        self.intention_pattern = re.compile(r"(?:^|\s)INTENTION\.\s+", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        has_intention = self.intention_pattern.search(turn.content)
        
        # If VTS uses INTENTION → violation
        if has_intention and turn.speaker_role == SpeakerRole.VTS:
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.HIGH,
                expected_text="Use INFORMATION, ADVICE, WARNING, or INSTRUCTION instead.",
                actual_text=turn.content,
                confidence=0.95,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="commission",
                recommendation="INTENTION is reserved for vessels announcing navigational actions."
            ))
        
        # If vessel announces navigation action without INTENTION → violation
        elif not has_intention and turn.speaker_role == SpeakerRole.VESSEL:
            # Heuristic: check if this is a navigational action announcement
            nav_action_words = [
                "alter course", "reduce speed", "increase speed", "turn", "anchor",
                "proceed", "stand on", "give way", "overtake"
            ]
            if any(word in turn.content.lower() for word in nav_action_words):
                # Check if the message has another marker (should have INTENTION)
                other_markers = [
                    "INFORMATION", "ADVICE", "WARNING", "INSTRUCTION",
                    "QUESTION", "ANSWER", "REQUEST"
                ]
                has_other_marker = any(marker in turn.content.upper() for marker in other_markers)
                
                if not has_other_marker:
                    violations.append(Violation(
                        rule_id=self.rule_id,
                        variable_name=self.variable_name,
                        turn_id=turn.id,
                        turn_content=turn.content,
                        risk_tier=RiskTier.ADVISORY,
                        expected_text="INTENTION. [navigational action]",
                        actual_text=turn.content,
                        confidence=0.70,
                        rule_type=RuleType.EXCHANGE,
                        category=self.category,
                        violation_type="omission",
                        recommendation="Use INTENTION marker when announcing navigational actions."
                    ))
        
        return violations


# ============================================================================
# NODE: STATE ADDRESSEE (R1 - Exchange Level)
# ============================================================================

class StateAddresseeNode(ExchangeRuleNode):
    """Check if the intended recipient is identified on opening turns"""
    
    def __init__(self):
        super().__init__(
            rule_id="R1",
            variable_name="State addressee",
            risk_tier=RiskTier.CRITICAL,
            category=RuleCategory.MESSAGE_STRUCTURE
        )
        self.addressee_pattern = re.compile(
            r"^([A-Z]+(?:\s+[A-Z]+)?)[,\.]?\s*(?:THIS IS|this is|this is\s+)?", 
            re.IGNORECASE
        )
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Only check opening turns or turns that start new topics
        if not turn.is_opening_turn:
            # Check if a new speaker is being addressed mid-exchange
            if previous_turn and previous_turn.speaker_role != turn.speaker_role:
                # Speaker changed - might need addressee
                if not self.addressee_pattern.search(turn.content):
                    violations.append(Violation(
                        rule_id=self.rule_id,
                        variable_name=self.variable_name,
                        turn_id=turn.id,
                        turn_content=turn.content,
                        risk_tier=RiskTier.CRITICAL,
                        expected_text="MV [name], this is [VTS name].",
                        actual_text=turn.content,
                        confidence=0.85,
                        rule_type=RuleType.EXCHANGE,
                        category=self.category,
                        violation_type="omission",
                        preceding_turn_id=previous_turn.id if previous_turn else None,
                        recommendation="When addressing a new station, state the addressee clearly."
                    ))
            return violations
        
        # Opening turn - must have addressee
        if not self.addressee_pattern.search(turn.content):
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.CRITICAL,
                expected_text="MV [name], this is [VTS name].",
                actual_text=turn.content,
                confidence=0.90,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                recommendation="State the addressee at the beginning of the transmission."
            ))
        
        return violations


# ============================================================================
# NODE: THIS IS (R2 - Exchange Level)
# ============================================================================

class ThisIsNode(ExchangeRuleNode):
    """Check if 'This is' is used correctly (only on establishing calls)"""
    
    def __init__(self):
        super().__init__(
            rule_id="R2",
            variable_name="This is / Identify calling station",
            risk_tier=RiskTier.CRITICAL,
            category=RuleCategory.MESSAGE_STRUCTURE
        )
        self.this_is_pattern = re.compile(r"this\s+is", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Only require "This is" on the opening turn of an exchange
        if turn.is_opening_turn:
            if not self.this_is_pattern.search(turn.content):
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.CRITICAL,
                    expected_text="MV [name], this is [VTS name].",
                    actual_text=turn.content,
                    confidence=0.90,
                    rule_type=RuleType.EXCHANGE,
                    category=self.category,
                    violation_type="omission",
                    recommendation="Use 'This is' to identify the calling station when establishing contact."
                ))
        else:
            # Check if "This is" is being misused on continuation turns
            if self.this_is_pattern.search(turn.content):
                # Check if the speaker is changing (new speaker)
                if previous_turn and previous_turn.speaker_id != turn.speaker_id:
                    pass  # New speaker may need to identify themselves
                else:
                    # Same speaker, continuing conversation - "This is" is unnecessary
                    violations.append(Violation(
                        rule_id=f"{self.rule_id}_unnecessary",
                        variable_name=self.variable_name,
                        turn_id=turn.id,
                        turn_content=turn.content,
                        risk_tier=RiskTier.ADVISORY,
                        expected_text="Continue the conversation without repeating 'This is'.",
                        actual_text=turn.content,
                        confidence=0.85,
                        rule_type=RuleType.EXCHANGE,
                        category=self.category,
                        violation_type="commission",
                        preceding_turn_id=previous_turn.id if previous_turn else None,
                        recommendation="'This is' is only needed when establishing contact. Once identified, you can continue without repeating it."
                    ))
        
        return violations


# ============================================================================
# NODE: OVER (R3 - Exchange Level)
# ============================================================================

class OverNode(ExchangeRuleNode):
    """Check if OVER is used when a reply is expected.

    2026-12-25 (2.3.0): with `every_handover`, any turn the other station
    follows is a handover (WP4.4: "absent where a handover of transmission is
    expected"), which is also how the corpus coders read it. Without it, only
    questions, requests, instructions and opening calls count, as in 2.2.0."""
    
    def __init__(self, every_handover: bool = True):
        self.every_handover = every_handover
        super().__init__(
            rule_id="R3",
            variable_name="Over",
            risk_tier=RiskTier.HIGH,
            category=RuleCategory.MESSAGE_STRUCTURE
        )
        self.over_pattern = re.compile(r"OVER\.?\s*$", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Check if this turn expects a reply
        expects_reply = self._expects_reply(turn) or (
            self.every_handover and self._is_handover(turn, session))
        
        if expects_reply:
            if not self.over_pattern.search(turn.content):
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.HIGH,
                    expected_text="[message content] Over.",
                    actual_text=turn.content,
                    confidence=0.88,
                    rule_type=RuleType.EXCHANGE,
                    category=self.category,
                    violation_type="omission",
                    recommendation="Use 'Over' when you expect a reply from the other station."
                ))
        else:
            # Check if OVER is being misused when no reply is expected
            if self.over_pattern.search(turn.content) and turn.is_closing_turn:
                # This is a closing turn with OVER - but OUT should be used
                violations.append(Violation(
                    rule_id=f"{self.rule_id}_misuse",
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.ADVISORY,
                    expected_text="[message content] Out.",
                    actual_text=turn.content,
                    confidence=0.85,
                    rule_type=RuleType.EXCHANGE,
                    category=self.category,
                    violation_type="commission",
                    recommendation="Use 'Out' when the exchange is complete and no reply is expected."
                ))
        
        return violations
    
    @staticmethod
    def _is_handover(turn: Turn, session: Session) -> bool:
        """Does the other station speak next in this exchange?"""
        exchange = session.get_exchange_by_turn(turn)
        turns = exchange.turns if exchange else []
        for here, after in zip(turns, turns[1:]):
            if here is turn:
                return after.speaker_id != turn.speaker_id
        return False
    
    def _expects_reply(self, turn: Turn) -> bool:
        """Determine if this turn expects a reply"""
        # Questions expect replies
        if "?" in turn.content:
            return True
        
        # Requests expect replies
        if "REQUEST." in turn.content.upper():
            return True
        
        # Instructions expect readbacks
        if "INSTRUCTION." in turn.content.upper():
            return True
        
        # Opening calls expect replies
        if turn.is_opening_turn:
            return True
        
        # Any turn with "Over" explicitly indicates a reply is expected
        if "OVER" in turn.content.upper():
            return True
        
        return False


# ============================================================================
# NODE: OUT (R4 - Exchange Level)
# ============================================================================

class OutNode(ExchangeRuleNode):
    """Check if OUT is used when the exchange is complete"""
    
    def __init__(self):
        super().__init__(
            rule_id="R4",
            variable_name="Out",
            risk_tier=RiskTier.HIGH,
            category=RuleCategory.MESSAGE_STRUCTURE
        )
        self.out_pattern = re.compile(r"OUT\.?\s*$", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # OUT should only be used on closing turns
        if turn.is_closing_turn:
            if session.get_exchange_by_turn(turn):
                # Check if OUT was used
                if not self.out_pattern.search(turn.content):
                    # Check if OVER was used instead
                    if "OVER" in turn.content.upper():
                        violation_type = "commission"
                        expected_text = "[message content] Out."
                        recommendation = "Use 'Out' when the exchange is complete and no reply is expected."
                    else:
                        violation_type = "omission"
                        expected_text = "[message content] Out."
                        recommendation = "End the exchange with 'Out'."
                    
                    violations.append(Violation(
                        rule_id=self.rule_id,
                        variable_name=self.variable_name,
                        turn_id=turn.id,
                        turn_content=turn.content,
                        risk_tier=RiskTier.ADVISORY,
                        expected_text=expected_text,
                        actual_text=turn.content,
                        confidence=0.88,
                        rule_type=RuleType.EXCHANGE,
                        category=self.category,
                        violation_type=violation_type,
                        recommendation=recommendation
                    ))
        
        return violations


# ============================================================================
# NODE: INSTRUCTION (R7 - Needs to distinguish from ADVICE)
# ============================================================================

class InstructionNode(ExchangeRuleNode):
    """Check if INSTRUCTION marker is used correctly (mandatory action)"""
    
    def __init__(self):
        super().__init__(
            rule_id="R7",
            variable_name="Instruction",
            risk_tier=RiskTier.CRITICAL,
            category=RuleCategory.MESSAGE_MARKERS
        )
        self.instruction_pattern = re.compile(r"(?:^|\s)INSTRUCTION\.\s+", re.IGNORECASE)
        self.mandatory_words = re.compile(r"(?:must|shall|is required to|are required to)", re.IGNORECASE)
        self.ambiguous_words = re.compile(r"(?:should|could|might|may|would)", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Check if the message contains an INSTRUCTION marker
        has_marker = self.instruction_pattern.search(turn.content)
        
        if has_marker:
            # Check if the instruction is mandatory (contains must/shall)
            if not self.mandatory_words.search(turn.content):
                # Check if it uses ambiguous words
                if self.ambiguous_words.search(turn.content):
                    violations.append(Violation(
                        rule_id=f"{self.rule_id}_ambiguous",
                        variable_name=self.variable_name,
                        turn_id=turn.id,
                        turn_content=turn.content,
                        risk_tier=RiskTier.CRITICAL,
                        expected_text="INSTRUCTION. [mandatory action] — use 'must' or 'shall'",
                        actual_text=turn.content,
                        confidence=0.88,
                        rule_type=RuleType.EXCHANGE,
                        category=self.category,
                        violation_type="commission",
                        recommendation="INSTRUCTION requires mandatory language (must/shall). If it's a recommendation, use ADVICE."
                    ))
        else:
            # Check if the message contains mandatory words but no marker
            # This should be INSTRUCTION
            if self.mandatory_words.search(turn.content):
                # But not if it's clearly a request
                if "?" not in turn.content and "REQUEST." not in turn.content.upper():
                    violations.append(Violation(
                        rule_id=f"{self.rule_id}_missing",
                        variable_name=self.variable_name,
                        turn_id=turn.id,
                        turn_content=turn.content,
                        risk_tier=RiskTier.CRITICAL,
                        expected_text="INSTRUCTION. [mandatory action]",
                        actual_text=turn.content,
                        confidence=0.80,
                        rule_type=RuleType.EXCHANGE,
                        category=self.category,
                        violation_type="omission",
                        recommendation="Use INSTRUCTION marker for mandatory directives."
                    ))
        
        return violations


# ============================================================================
# NODE: FULLY WORDED QUESTIONS (R12 - Lexical)
# ============================================================================

class FullyWordedQuestionsNode(LexicalRuleNode):
    """Check if questions are fully worded, not fragments"""
    
    def __init__(self):
        super().__init__(
            "R12",
            "Fully worded questions",
            RiskTier.HIGH,
            RuleCategory.SENTENCE_STRUCTURE,
            r"^\?\s*$|^[A-Za-z]+\?$|^[A-Za-z]+\s+[A-Za-z]+\?$",  # Too short/fragmented
            "QUESTION. What is your [information]?"
        )
        self.question_word_pattern = re.compile(r"\b(?:what|where|when|why|who|how|which)\b", re.IGNORECASE)
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        violations = []
        
        # Only check turns that contain questions
        if "?" not in turn.content:
            return violations
        
        # Check if the question is complete
        is_fragment = len(turn.content.split()) < 4  # Heuristic: fewer than 4 words = fragment
        has_question_word = self.question_word_pattern.search(turn.content)
        
        if is_fragment or not has_question_word:
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.HIGH,
                expected_text="QUESTION. What is your [information]?",
                actual_text=turn.content,
                confidence=0.85,
                rule_type=RuleType.LEXICAL,
                category=self.category,
                violation_type="omission",
                recommendation="Use fully worded questions with question words (what, where, why, how)."
            ))
        
        return violations


# ============================================================================
# NODE: FULLY WORDED ANSWERS (R13 - Lexical/Exchange)
# ============================================================================

class FullyWordedAnswersNode(ExchangeRuleNode):
    """Check if answers are fully worded, not just 'Yes' or 'No'"""
    
    def __init__(self):
        super().__init__(
            rule_id="R13",
            variable_name="Fully worded answers",
            risk_tier=RiskTier.HIGH,
            category=RuleCategory.SENTENCE_STRUCTURE
        )
        self.yes_no_pattern = re.compile(r"^(?:Yes|No|Yeah|Nope|Yep|Sure|OK|Okay)\s*$", re.IGNORECASE)
    
    async def evaluate_with_context(self, turn: Turn, previous_turn: Optional[Turn], 
                                     session: Session) -> List[Violation]:
        violations = []
        
        # Only check if this is a response to a question
        if not previous_turn or "?" not in previous_turn.content:
            return violations
        
        # Check if the answer is just Yes/No
        if self.yes_no_pattern.match(turn.content.strip()):
            violations.append(Violation(
                rule_id=self.rule_id,
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.HIGH,
                expected_text="ANSWER. Yes/No, [full answer content]",
                actual_text=turn.content,
                confidence=0.92,
                rule_type=RuleType.EXCHANGE,
                category=self.category,
                violation_type="omission",
                preceding_turn_id=previous_turn.id,
                recommendation="Provide fully worded answers—'Yes' or 'No' alone is insufficient."
            ))
        
        return violations


# ============================================================================
# NODE: MODAL VERBS (R16 - Lexical)
# ============================================================================

class ModalVerbsNode(LexicalRuleNode):
    """Check for ambiguous modal verbs (should, could, might, may)"""
    
    def __init__(self):
        super().__init__(
            "R16",
            "Modal verbs",
            RiskTier.HIGH,
            RuleCategory.UNRECOMMENDED,
            r"\b(?:should|could|might|may|would)\b",  # NOT will/must/can
            "ADVICE. [action]. / INSTRUCTION. [mandatory action]."
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        violations = []
        
        # Find all ambiguous modal verbs
        ambiguous_modals = ["should", "could", "might", "may", "would"]
        found_modals = []
        
        for modal in ambiguous_modals:
            if re.search(rf"\b{modal}\b", turn.content, re.IGNORECASE):
                found_modals.append(modal)
        
        if found_modals:
            # Check if the message has a marker
            markers = ["INFORMATION", "ADVICE", "WARNING", "INSTRUCTION", 
                       "QUESTION", "ANSWER", "REQUEST", "INTENTION"]
            has_marker = any(marker in turn.content.upper() for marker in markers)
            
            if not has_marker:
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.HIGH,
                    expected_text="Replace ambiguous modal with a proper message marker.",
                    actual_text=f"Contains: {', '.join(found_modals)}",
                    confidence=0.92,
                    rule_type=RuleType.LEXICAL,
                    category=self.category,
                    violation_type="commission",
                    recommendation=f"Replace '{', '.join(found_modals)}' with a clear message marker (ADVICE, WARNING, INSTRUCTION, etc.)."
                ))
        
        return violations


# ============================================================================
# NODE: FORMS OF POLITENESS (R22 - Advisory/Lexical)
# ============================================================================

class FormsOfPolitenessNode(LexicalRuleNode):
    """Check for excessive politeness (advisory only)"""
    
    def __init__(self):
        super().__init__(
            "R22",
            "Forms of politeness",
            RiskTier.ADVISORY,
            RuleCategory.UNRECOMMENDED,
            r"\b(?:please|thank you|thanks|good (?:morning|afternoon|evening|day|night|watch)|hello|"
            r"welcome|have a (?:safe|good|nice|pleasant))\b"
            r"|(?:^|[.!?]\s*)(?:morning|afternoon|evening)\s*(?=[.,!]|$)",
            "Use direct, concise phrasing without unnecessary politeness markers."
        )


# ============================================================================
# NODE: LOCAL LANGUAGE (R21 - Semantic/Manual)
# ============================================================================

class LocalLanguageNode(RuleNode):
    """Placeholder for local language detection (requires manual/LLM)"""
    
    def __init__(self):
        super().__init__(
            "R21",
            "Use of local language",
            RiskTier.ADVISORY,
            RuleType.SEMANTIC,
            RuleCategory.UNRECOMMENDED
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        # Placeholder - requires external validation
        return []


# ============================================================================
# NODE: ALPHABET (R31 - Lexical)
# ============================================================================

# 2026-12-25: standard abbreviations written letter by letter ("E T A", "E.T.A.").
# R31 is about spelling call signs, waypoints and names, not these. Speech
# recognition may write either form, so both must be judged the same.
_ABBREVIATIONS = ("TCPA", "DGPS", "ECDIS", "SMCP", "MMSI", "ETA", "ETD", "VTS",
                  "CPA", "UTC", "GPS", "AIS", "VHF", "IMO")
_SPELT_ABBREVIATION = re.compile(
    r"\b(?:" + "|".join(r"[ .]\s?".join(a) for a in _ABBREVIATIONS) + r")\b")


class AlphabetNode(LexicalRuleNode):
    """Check for proper phonetic alphabet usage"""
    
    def __init__(self):
        self.phonetic_alphabet = {
            "ALFA", "BRAVO", "CHARLIE", "DELTA", "ECHO", "FOXTROT", "GOLF",
            "HOTEL", "INDIA", "JULIETT", "KILO", "LIMA", "MIKE", "NOVEMBER",
            "OSCAR", "PAPA", "QUEBEC", "ROMEO", "SIERRA", "TANGO", "UNIFORM",
            "VICTOR", "WHISKY", "X-RAY", "YANKEE", "ZULU"
        }
        super().__init__(
            "R31",
            "Alphabet",
            RiskTier.HIGH,
            RuleCategory.COMMUNICATION_CODES,
            r"\b[A-Z]\b",  # Single letters (should be phonetic)
            "Use phonetic alphabet for spelling."
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        violations = []
        text = _SPELT_ABBREVIATION.sub(
            lambda m: re.sub(r"[ .]", "", m.group()), turn.content)
        
        # Find single letters that aren't in the phonetic alphabet
        # 2026-12-24: the X of "X-ray" is already phonetic, and a lone "I" is the
        # pronoun. "I" counts as a spelled letter only beside another one.
        # Text typed entirely in capitals is handled the same way.
        single_letters = [
            m.group(1) for m in re.finditer(r"\b([A-Z])\b(?!-?RAY\b)(?!')", text,
                                            re.IGNORECASE)
            if m.group(1).isupper() and (
                m.group(1) != "I"
                or re.search(r"\b[A-Z][ .-]+$", text[:m.start()])
                or re.match(r"[ .-]+[A-Z]\b", text[m.end():]))]
        
        for letter in single_letters:
            if letter not in self.phonetic_alphabet:
                # Check if the letter is part of a known abbreviation or unit
                # Skip common abbreviations
                if letter in ["M", "E", "N", "S", "W", "V", "D", "A", "P", "F"]:
                    # These could be abbreviations - skip simple detection
                    continue
                
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.HIGH,
                    expected_text=f"Phonetic: {self.letter_to_phonetic(letter)}",
                    actual_text=letter,
                    confidence=0.80,
                    rule_type=RuleType.LEXICAL,
                    category=self.category,
                    violation_type="commission",
                    recommendation=f"Use phonetic alphabet: {self.letter_to_phonetic(letter)}"
                ))
                break  # One violation per turn is enough
        
        return violations
    
    def letter_to_phonetic(self, letter: str) -> str:
        """Convert a letter to its phonetic equivalent"""
        mapping = {
            'A': 'ALFA', 'B': 'BRAVO', 'C': 'CHARLIE', 'D': 'DELTA',
            'E': 'ECHO', 'F': 'FOXTROT', 'G': 'GOLF', 'H': 'HOTEL',
            'I': 'INDIA', 'J': 'JULIETT', 'K': 'KILO', 'L': 'LIMA',
            'M': 'MIKE', 'N': 'NOVEMBER', 'O': 'OSCAR', 'P': 'PAPA',
            'Q': 'QUEBEC', 'R': 'ROMEO', 'S': 'SIERRA', 'T': 'TANGO',
            'U': 'UNIFORM', 'V': 'VICTOR', 'W': 'WHISKY', 'X': 'X-RAY',
            'Y': 'YANKEE', 'Z': 'ZULU'
        }
        return mapping.get(letter.upper(), letter)


# ============================================================================
# NODE: DIGITS (R32 - Lexical)
# ============================================================================

class DigitsNode(LexicalRuleNode):
    """Check for digit-by-digit number pronunciation"""
    
    def __init__(self):
        super().__init__(
            "R32",
            "Digits",
            RiskTier.CRITICAL,
            RuleCategory.COMMUNICATION_CODES,
            r"\b(?:hundred|thousand|million|ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b",
            "Speak numbers digit-by-digit."
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        violations = []
        
        # Check for compound number words
        compound_patterns = [
            r"\b(?:hundred|thousand|million)\b",
            r"\b(?:ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\s+(?:one|two|three|four|five|six|seven|eight|nine)\b"
        ]
        
        for pattern in compound_patterns:
            matches = re.finditer(pattern, turn.content, re.IGNORECASE)
            for match in matches:
                # Check if this is a rudder angle (exception)
                if "rudder" in turn.content.lower() or "course" in turn.content.lower():
                    # Rudder angles can be spoken as whole numbers
                    continue
                
                violations.append(Violation(
                    rule_id=self.rule_id,
                    variable_name=self.variable_name,
                    turn_id=turn.id,
                    turn_content=turn.content,
                    risk_tier=RiskTier.CRITICAL,
                    expected_text="Digit-by-digit: one-two-zero",
                    actual_text=match.group(),
                    confidence=0.90,
                    rule_type=RuleType.LEXICAL,
                    category=self.category,
                    violation_type="commission",
                    recommendation=f"Speak numbers digit-by-digit: say '{self.digits_to_phrase(match.group())}'"
                ))
                break  # One violation per turn is enough
        
        return violations
    
    def digits_to_phrase(self, number_text: str) -> str:
        """Convert a number word to digit-by-digit phrase"""
        # Very simplified - would need more robust parsing
        digit_words = {
            'zero': 'zero', 'one': 'one', 'two': 'two', 'three': 'three',
            'four': 'four', 'five': 'five', 'six': 'six', 'seven': 'seven',
            'eight': 'eight', 'nine': 'nine'
        }
        return f"'{number_text}' -> digit-by-digit"


# ============================================================================
# NODE: SIMPLE SENTENCES (R15 - Lexical/Clause detection)
# ============================================================================

_COURTESY_WORDS = re.compile(
    r"\b(?:good|morning|afternoon|evening|day|night|hello|thank|thanks|you|you['’]re|very|much|"
    r"welcome|sir|captain|yes|no|yeah|ok|okay|well|all|right|correct|that|is|that['’]s|received|"
    r"understood|copied|copy|roger|over|out|this|station|vts|vessel|motor|mv|m/v|radio|please|"
    + "|".join(m.value.lower() for m in MessageMarker) + r")\b", re.IGNORECASE)


def _is_call_or_courtesy(sentence: str) -> bool:
    """Nothing left once calls, greetings, acknowledgements and markers are taken
    out. A name of one or two words ("MV Sea Star") still counts as a call."""
    left = re.sub(r"[^\w\s/'’-]", " ", _COURTESY_WORDS.sub(" ", sentence)).split()
    called = re.search(r"\b(?:vts|vessel|mv|m/v|station|radio|this is)\b", sentence, re.IGNORECASE)
    return not left or bool(called and len(left) <= 2 and all(w[:1].isupper() for w in left))


class SimpleSentencesNode(LexicalRuleNode):
    """Check for overly complex sentences (multiple clauses).

    THRESHOLD PROVENANCE — 3 clauses maximum.
    Attributed by the project lead to IALA G1132 §5.1.1: "A maximum of two
    message markers and two phrases should be used in one transmission";
    3 clauses is the agreed working interpretation of that guidance
    (decision recorded 2026-08-28).

    NOT INDEPENDENTLY VERIFIED HERE — the IALA G1132 text is not in this
    repository, so this citation is carried on attribution, not on a source
    check. It is recorded explicitly because the rule it replaces
    (Phase 1 V3.1, "flag if over 40 words") carried NO citation anywhere,
    which is how an arbitrary threshold survived into a published F1 figure.
    Confirm against the source before the number appears in the thesis.

    COMMA HANDLING — clauses split on [;.!?], deliberately NOT on commas.
    The SMCP calling format is itself comma-delimited ("MV Viking, this is
    VTS"), so treating a comma as a clause boundary flagged the standard
    calling format as a complexity fault. Measured on the DigiMar corpus
    (103 files, 632 turns) the comma-splitting version fired on 69% of all
    turns — over-flagging on a scale that would have dominated any
    engine-comparison run, in the same way the 40-word proxy did in Phase 1.
    """

    def __init__(self):
        super().__init__(
            "R15",
            "Simple sentences",
            RiskTier.ADVISORY,
            RuleCategory.SENTENCE_STRUCTURE,
            r"\b(?:and|but|or|because|so|although|while|whereas|if|when|since|as)\b",  # Clause connectors
            "Use simple sentences—one topic per transmission."
        )
        # IALA G1132 §5.1.1 (attributed) — see class docstring.
        self.max_clause_threshold = 3

    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        violations = []

        # 2026-12-25: the aspect is about a SENTENCE, so connectors are counted per
        # sentence (the worst one), and full stops inside numbers do not split.
        sentences = [c.strip() for c in re.split(r"[;!?]|\.(?!\d)", turn.content) if c.strip()]
        connectors = max((re.findall(
            r"\b(?:and|but|or|because|so|although|while|whereas|if|when|since|as)\b",
            c, re.IGNORECASE) for c in sentences), key=len, default=[])

        # Count punctuation-based clauses. Commas are punctuation inside the
        # SMCP calling format, not clause boundaries — see class docstring.
        # Calls, greetings and acknowledgements ("Vessel. Station VTS. Good
        # morning.") carry no information of their own and are not counted.
        clauses = [c for c in sentences if not _is_call_or_courtesy(c)]
        
        # Check message marker count (max 2 per IALA)
        markers = re.findall(
            r"(?:INFORMATION|ADVICE|WARNING|INSTRUCTION|QUESTION|ANSWER|REQUEST|INTENTION)",
            turn.content,
            re.IGNORECASE
        )
        
        if len(markers) > 2:
            violations.append(Violation(
                rule_id=f"{self.rule_id}_markers",
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text="Maximum 2 message markers and 2 phrases per transmission.",
                actual_text=f"Contains {len(markers)} markers",
                confidence=0.90,
                rule_type=RuleType.LEXICAL,
                category=self.category,
                violation_type="commission",
                recommendation="Keep transmissions to a maximum of 2 message markers and 2 phrases."
            ))
        
        if len(clauses) > self.max_clause_threshold:
            violations.append(Violation(
                rule_id=f"{self.rule_id}_clauses",
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text="Use simple sentences—one topic per transmission.",
                actual_text=f"Contains {len(clauses)} clauses",
                confidence=0.80,
                rule_type=RuleType.LEXICAL,
                category=self.category,
                violation_type="commission",
                recommendation="Break long messages into separate transmissions."
            ))
        
        if len(connectors) > 1:
            violations.append(Violation(
                rule_id=f"{self.rule_id}_connectors",
                variable_name=self.variable_name,
                turn_id=turn.id,
                turn_content=turn.content,
                risk_tier=RiskTier.ADVISORY,
                expected_text="Avoid complex sentences with multiple connectors.",
                actual_text=f"Contains connectors: {', '.join(connectors)}",
                confidence=0.85,
                rule_type=RuleType.LEXICAL,
                category=self.category,
                violation_type="commission",
                recommendation="Use separate, simple sentences instead of complex structures."
            ))
        
        return violations


# ============================================================================
# NODE: S+V+O (R14 - Semantic)
# ============================================================================

class SVONode(RuleNode):
    """Placeholder for SVO detection (requires NLP)"""
    
    def __init__(self):
        super().__init__(
            "R14",
            "Subject + verb + object",
            RiskTier.HIGH,
            RuleType.SEMANTIC,
            RuleCategory.SENTENCE_STRUCTURE
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        # Placeholder - requires NLP parsing (spaCy, etc.)
        return []


# ============================================================================
# NODE: FORMALITY (R33 - Manual)
# ============================================================================

class FormalityNode(LexicalRuleNode):
    """On trial (2.3.0), never scored: casual words. It hears vocabulary, not
    tone. Politeness, "Roger" and "Copy that" belong to R22, R19 and R20."""
    
    def __init__(self):
        super().__init__(
            "R33",
            "Formality",
            RiskTier.ADVISORY,
            RuleCategory.COMMUNICATION_STYLE,
            r"\b(?:ok|okay|yeah|yep|yup|nope|nah|hey|hi|bye|see you|no problem|no worries|"
            r"guys|mate|buddy|cheers|gonna|wanna|gotta|kinda)\b",
            "formal wording"
        )


# ============================================================================
# NODE: PACE (R34 - Audio)
# ============================================================================

class PaceNode(RuleNode):
    """Placeholder for pace detection (requires audio analysis)"""
    
    def __init__(self):
        super().__init__(
            "R34",
            "Pace",
            RiskTier.ADVISORY,
            RuleType.AUDIO,
            RuleCategory.COMMUNICATION_STYLE
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        # Placeholder - requires audio processing
        return []


# ============================================================================
# NODE: CLARITY (R35 - Audio)
# ============================================================================

class ClarityNode(RuleNode):
    """Placeholder for clarity detection (requires audio analysis)"""
    
    def __init__(self):
        super().__init__(
            "R35",
            "Clarity",
            RiskTier.HIGH,
            RuleType.AUDIO,
            RuleCategory.COMMUNICATION_STYLE
        )
    
    async def evaluate(self, turn: Turn, session: Session) -> List[Violation]:
        # Placeholder - requires audio processing
        return []


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def extract_keywords(text: str) -> List[str]:
    """Extract key words from a message for matching"""
    # Remove common stop words and get significant words
    stop_words = {'the', 'a', 'an', 'to', 'for', 'of', 'with', 'on', 'at', 'from',
                  'by', 'in', 'into', 'through', 'during', 'including', 'this',
                  'that', 'these', 'those', 'your', 'my', 'his', 'her', 'our'}
    
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    keywords = [w for w in words if w not in stop_words and len(w) > 2]
    return keywords

# Digit words, in the SMCP spoken forms. "niner" is included because the
# spoken form differs from the written one and a transcript may carry either.
_DIGIT_WORDS = {
    "zero": "0", "oh": "0", "nought": "0",
    "one": "1", "two": "2", "three": "3", "tree": "3", "four": "4", "fower": "4",
    "five": "5", "fife": "5", "six": "6", "seven": "7", "eight": "8",
    "nine": "9", "niner": "9",
}

_NUMERIC_TOKEN = re.compile(
    r"\b(\d+|" + "|".join(sorted(_DIGIT_WORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE)


def extract_numeric_sequence(text: str) -> List[str]:
    """Ordered list of the numeric values spoken in `text`.

    2026-08-28, FIX 4. This is what makes an incorrect read-back detectable.
    The previous check compared SETS of keywords, and a transposition has an
    identical set — "one eight zero" and "zero eight one" share every word, so
    set intersection reported a valid read-back for a transposed heading, the
    exact failure this rule exists to catch.

    Digits and digit words are normalised to the same representation, so
    "270" read back as "two seven zero" matches, while "one eight zero" read
    back as "zero eight one" does not. ORDER IS PRESERVED — that is the point.
    """
    out: List[str] = []
    for tok in _NUMERIC_TOKEN.findall(text):
        low = tok.lower()
        if low in _DIGIT_WORDS:
            out.append(_DIGIT_WORDS[low])
        else:
            out.extend(list(tok))      # "270" -> ["2","7","0"], comparable with digit words
    return out


def numeric_readback_matches(instruction: str, response: str) -> bool:
    """True when the response repeats the instruction's numbers, in order.

    An instruction carrying no numbers cannot be checked this way, so it
    returns True and the caller falls back to its other tests — absence of
    evidence is not evidence of a bad read-back.
    """
    expected = extract_numeric_sequence(instruction)
    if not expected:
        return True
    return expected == extract_numeric_sequence(response)


def extract_action(text: str) -> str:
    r"""Extract the action from a message, for the learner-facing correction.

    2026-08-28, FIX 5. The patterns required `[\d]+`, but SMCP requires digit
    WORDS — so on compliant text every pattern missed and this returned the
    literal string "the action", rendering the recommendation as
    "Received. I will the action". The number group now accepts digits or
    digit words.
    """
    num = r"(?:[\d]+|(?:" + "|".join(_DIGIT_WORDS) + r")(?:\s+(?:" + "|".join(_DIGIT_WORDS) + r"))*)"
    patterns = [
        r'alter\s+course\s+to\s+' + num,
        r'reduce\s+speed\s+to\s+' + num,
        r'increase\s+speed\s+to\s+' + num,
        r'change\s+to\s+(?:vhf\s+)?channel\s+' + num,
        r'proceed\s+to\s+[\w\s]+',
        r'anchor\s+in\s+[\w\s]+',
        r'stay\s+[a-zA-Z]+',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group().strip()
    return "the action"

def extract_matched(text: str, pattern: re.Pattern) -> str:
    """Extract the matched text from a pattern"""
    match = pattern.search(text)
    return match.group(0) if match else text[:30] + "..."

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

async def _demo_main():
    """Example usage of the graph engine"""
    engine = GraphEngine()
    
    # Example session data
    session = Session(id="demo_session")
    
    # Create exchange
    exchange = Exchange(id=1)
    
    # Add turns
    turn1 = Turn(
        id=1,
        exchange_id=1,
        speaker_id="vts_1",
        speaker_role=SpeakerRole.VTS,
        content="VTS Centre to MV Seabass, this is VTS Centre. INSTRUCTION. Alter course to 270. Over.",
        timestamp=datetime.now(),
        is_opening_turn=True
    )
    exchange.turns.append(turn1)
    
    turn2 = Turn(
        id=2,
        exchange_id=1,
        speaker_id="vessel_1",
        speaker_role=SpeakerRole.VESSEL,
        content="Wilco.",
        timestamp=datetime.now(),
        is_response_to=1
    )
    exchange.turns.append(turn2)
    
    # Mark as complete
    exchange.is_complete = True
    session.exchanges.append(exchange)
    
    # Evaluate
    results = await engine.evaluate_session(session)
    
    print(f"Violations found: {len(results['violations'])}")
    print(f"Escalated: {results['escalated']}")
    for violation in results['violations']:
        print(f"  - {violation.variable_name}: {violation.recommendation}")

if __name__ == "__main__":
    pass