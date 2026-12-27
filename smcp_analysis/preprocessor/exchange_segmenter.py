"""
exchange_segmenter.py — raw transcript → Session / Exchange / Turn.

2026-08-28. Fix 2 of 5 from the Phase 2 review.

WHAT WAS WRONG
--------------
`_group_into_exchanges()` started a NEW exchange whenever the speaker role
changed, unless the previous turn happened to contain a "?". But a VHF exchange
is by definition an alternation of speakers, so a normal three-turn exchange
was split into three single-turn exchanges:

    3-turn exchange (VTS -> Vessel -> VTS)  ->  3 exchanges, 1 turn each

Because `get_previous_turn()` resolves within an exchange, it then returned
None for every turn, and all 14 EXCHANGE-type nodes silently degraded to
no-ops — read-back, Over/Out, Understood, Stand by, Completeness, Intention,
This is. That is the entire capability Phase 2 exists to add.

WHAT REPLACES IT
----------------
Segmentation follows the prowords, which is what they are for:

    OVER  -> "I have finished speaking and expect a reply."  Exchange CONTINUES.
    OUT   -> "This exchange is finished."                    Exchange ENDS.

Speaker alternation is the normal case within an exchange, never a boundary.
The old code already computed `is_over` and then never used it.

FALLBACK, stated plainly: real transcripts often omit OUT. When no OUT is ever
seen the whole transcript becomes one exchange, which over-groups. That is the
deliberate direction to err — over-grouping gives an exchange rule too much
context and it declines to fire; under-grouping gives it none and disables it
silently. A boundary heuristic based on content was considered and rejected:
guessing structure from wording is what produced the V1.1 over-flagging in the
Phase 1 engine.

TYPES: this module now imports Turn/Exchange/Session/SpeakerRole from
smcp_analysis.data_model rather than declaring its own. The duplicate
declarations had drifted (message_marker: str vs MessageMarker, timestamp:
int vs datetime), which is what disabled every marker-gated rule.
"""

import re
from typing import Dict, List, Optional

from smcp_analysis.data_model import (
    Exchange, MessageMarker, Session, SpeakerRole, Turn,
)


class ExchangeSegmenter:
    """Converts a raw transcript into structured Exchange / Turn objects."""

    def __init__(self):
        self.out_pattern = re.compile(r'\bOUT\.?\s*$', re.IGNORECASE)
        self.over_pattern = re.compile(r'\bOVER\.?\s*$', re.IGNORECASE)
        self.marker_pattern = re.compile(
            r'\b(INFORMATION|ADVICE|WARNING|INSTRUCTION|QUESTION|ANSWER|REQUEST|INTENTION)\b',
            re.IGNORECASE,
        )
        self.speaker_label = re.compile(r'^\s*\[([^\]]+)\]\s*(.*)$')
        self.question_pattern = re.compile(r'\?')
        self.readback_pattern = re.compile(
            r'\b(?:received|roger|copy|wilco|understood|will|shall)\b', re.IGNORECASE)
        self.role_keywords = {
            SpeakerRole.VTS:    ['VTS', 'CENTRE', 'CENTER', 'HARBOUR', 'HARBOR',
                                 'PORT', 'RADIO', 'CONTROL', 'TRAFFIC'],
            SpeakerRole.PILOT:  ['PILOT'],
            SpeakerRole.VESSEL: ['MV', 'M/V', 'SHIP', 'VESSEL', 'TANKER',
                                 'CONTAINER', 'BOAT'],
        }

    # ── public API ──────────────────────────────────────────────────────────
    def segment(self, transcript: str,
                speaker_mapping: Optional[Dict[str, str]] = None) -> List[Exchange]:
        turns = self._parse_turns(transcript, speaker_mapping or {})
        return self._group_into_exchanges(turns)

    # ── parsing ─────────────────────────────────────────────────────────────
    def _parse_turns(self, transcript: str, speaker_mapping: Dict[str, str]) -> List[Turn]:
        turns: List[Turn] = []
        turn_id = 0
        for raw_line in transcript.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            m = self.speaker_label.match(line)
            if m:
                speaker_id, content = m.group(1).strip(), m.group(2).strip()
            elif turns:
                # Continuation of the previous speaker's turn.
                turns[-1].content = f"{turns[-1].content} {line}".strip()
                turns[-1].word_count = len(turns[-1].content.split())
                continue
            else:
                speaker_id, content = "UNKNOWN", line
            if not content:
                continue
            turn_id += 1
            turns.append(self._create_turn(turn_id, speaker_id, content, speaker_mapping))
        return turns

    def _create_turn(self, turn_id: int, speaker_id: str, content: str,
                     speaker_mapping: Dict[str, str]) -> Turn:
        content = content.strip()
        role = self._identify_role(speaker_id, content, speaker_mapping)

        marker = None
        marker_match = self.marker_pattern.search(content)
        if marker_match:
            try:
                marker = MessageMarker(marker_match.group(1).upper())
            except ValueError:
                marker = None

        return Turn(
            id=turn_id,
            exchange_id=0,                 # assigned during grouping
            speaker_id=speaker_id,
            speaker_role=role,
            content=content,
            timestamp=turn_id,             # sequence order; real clocks come from the dashboard
            message_marker=marker,
            contains_question=bool(self.question_pattern.search(content)),
            word_count=len(content.split()),
            has_readback=bool(self.readback_pattern.search(content)),
        )

    def _identify_role(self, speaker_id: str, content: str,
                       speaker_mapping: Dict[str, str]) -> SpeakerRole:
        """Role from an explicit mapping, else from the speaker LABEL.

        Only the label is consulted, never the message body. Matching on
        content made a VTS turn that merely mentions "MV Seabass" resolve to
        VESSEL — and speaker role gates the read-back rules, so a misread role
        silently disables them for that turn.
        """
        if speaker_id in speaker_mapping:
            try:
                return SpeakerRole(speaker_mapping[speaker_id].lower())
            except ValueError:
                pass
        label = speaker_id.upper()
        for role, keywords in self.role_keywords.items():
            if any(k in label for k in keywords):
                return role
        return SpeakerRole.UNKNOWN

    # ── grouping ────────────────────────────────────────────────────────────
    def _group_into_exchanges(self, turns: List[Turn]) -> List[Exchange]:
        """Group turns into exchanges on OUT. Speaker change is NOT a boundary."""
        exchanges: List[Exchange] = []
        current: Optional[Exchange] = None
        exchange_id = 0

        for turn in turns:
            if current is None:
                exchange_id += 1
                current = Exchange(id=exchange_id, initiated_by=turn.speaker_role)

            turn.exchange_id = current.id
            current.turns.append(turn)

            if len(current.turns) == 1:
                turn.is_opening_turn = True
            else:
                prev = current.turns[-2]
                if prev.contains_question or prev.message_marker in (
                    MessageMarker.QUESTION, MessageMarker.INSTRUCTION,
                    MessageMarker.ADVICE, MessageMarker.REQUEST,
                ):
                    turn.is_response_to = prev.id

            # OUT closes the exchange. OVER explicitly does NOT — it hands the
            # transmission over and the exchange continues with the reply.
            if self.out_pattern.search(turn.content):
                turn.is_closing_turn = True
                current.is_complete = True
                exchanges.append(current)
                current = None

        if current is not None:
            # Ran out of turns without an OUT — a truncated or informal exchange.
            # Recorded as incomplete rather than quietly marked complete, so
            # Completeness (R36) can see it for what it is.
            current.is_complete = False
            # The last transmission closes the exchange even though nobody said
            # OUT; that omission is what R4 checks, and it could never fire while
            # only turns already ending in OUT were marked. A last turn ending in
            # OVER still expects a reply: a cut recording, not a missing OUT.
            last = current.turns[-1]
            last.is_closing_turn = not self.over_pattern.search(last.content)
            exchanges.append(current)

        return exchanges


class TranscriptToSession:
    """Converts a raw transcript into the Session object the graph engine takes."""

    def __init__(self):
        self.segmenter = ExchangeSegmenter()

    def convert(self, transcript: str,
                speaker_mapping: Optional[Dict[str, str]] = None,
                session_id: Optional[str] = None) -> Session:
        exchanges = self.segmenter.segment(transcript, speaker_mapping)
        return Session(
            id=session_id or f"session_{len(exchanges)}_{sum(len(e.turns) for e in exchanges)}",
            exchanges=exchanges,
        )
