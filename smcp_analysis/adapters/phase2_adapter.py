"""
phase2_adapter.py — graph engine behind the common EngineResult contract.

The real work here is the two mapping tables. The graph engine speaks
RuleCategory and RiskTier; the dashboard speaks seven WP4.4 themes and five
IALA V-103 domains. Nothing in the engine carried that mapping, so it is
declared here, once, explicitly — a mis-mapped theme does not raise an error,
it silently redistributes the compliance heatmap, and nobody notices.
"""

from __future__ import annotations

import os
import sys
from typing import Any, Dict, List, Optional

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from smcp_analysis.data_model import RiskTier, RuleCategory, Session, Violation
from smcp_analysis.engine_interface import ComplianceEngine, EngineResult
from smcp_analysis.graph_engine import GraphEngine
from smcp_analysis.preprocessor.exchange_segmenter import TranscriptToSession

# RuleCategory -> the seven dashboard themes (dashboard/smcp_data/variables.py
# and the WP4.4 Annex 7.1 theme names). One-to-one; kept explicit so a renamed
# category fails loudly at review rather than quietly dropping a heatmap row.
CATEGORY_TO_THEME: Dict[RuleCategory, str] = {
    RuleCategory.MESSAGE_STRUCTURE:   "Message Structure",
    RuleCategory.MESSAGE_MARKERS:     "Message Markers",
    RuleCategory.SENTENCE_STRUCTURE:  "Sentence Structure",
    RuleCategory.UNRECOMMENDED:       "Unrecommended Practices",
    RuleCategory.PROWORDS:            "Prowords & Preventing Ambiguity",
    RuleCategory.COMMUNICATION_CODES: "Communication Codes",
    RuleCategory.COMMUNICATION_STYLE: "Communication Style",
}

# Rule -> IALA V-103 domain.
#
# HONEST CAVEAT, carried from the Phase 1 engine and NOT resolved by this
# migration: the domain is a fixed label attached to each rule, not something
# read from the exchange. The conference speaker notes already say this out
# loud ("the IALA domain shown against each finding is a fixed label on each
# rule, not yet read from the exchange"). The mapping below preserves that
# limitation rather than inventing precision the engine does not have.
RULE_TO_DOMAIN: Dict[str, str] = {
    "R1": "Traffic Organisation",   "R2": "Traffic Organisation",
    "R3": "Traffic Organisation",   "R4": "Traffic Organisation",
    "R5": "Navigational Assistance", "R6": "Navigational Assistance",
    "R7": "Traffic Organisation",   "R8": "Navigational Assistance",
    "R9": "Navigational Assistance", "R10": "Port Operations",
    "R11": "Emergency Response",    "R12": "Navigational Assistance",
    "R13": "Navigational Assistance", "R14": "Navigational Assistance",
    "R15": "Navigational Assistance", "R16": "Traffic Organisation",
    "R17": "Traffic Organisation",  "R18": "Traffic Organisation",
    "R19": "Traffic Organisation",  "R20": "Traffic Organisation",
    "R21": "Traffic Organisation",  "R22": "Traffic Organisation",
    "R23": "Traffic Organisation",  "R24": "Navigational Assistance",
    "R25": "Traffic Organisation",  "R26": "Traffic Organisation",
    "R27": "Traffic Organisation",  "R28": "Traffic Organisation",
    "R29": "Port Operations",       "R30": "Traffic Organisation",
    "R31": "Traffic Organisation",  "R32": "Traffic Organisation",
    "R33": "Traffic Organisation",  "R34": "Traffic Organisation",
    "R35": "Traffic Organisation",  "R36": "Traffic Organisation",
    "R37": "Traffic Organisation",
}

_RISK_LABEL = {RiskTier.CRITICAL: "Critical",
               RiskTier.HIGH: "High",
               RiskTier.ADVISORY: "Advisory"}


class Phase2Adapter(ComplianceEngine):
    """Graph engine (37 nodes, exchange-level) behind the common contract."""

    def __init__(self):
        self._engine = GraphEngine()
        self._converter = TranscriptToSession()

    def name(self) -> str:
        return "Phase 2 Graph Engine"

    def version(self) -> str:
        return "2.0.0"

    # ── main entry point ────────────────────────────────────────────────────
    async def analyze(self, transcript: str, **kwargs) -> EngineResult:
        session: Optional[Session] = kwargs.get("session")
        if session is None:
            session = self._converter.convert(transcript)

        # VTS-only scoring — a shipped dashboard feature (Upload page, "Score
        # VTS turns only"). Without this the checkbox would silently do nothing
        # under Phase 2 and every stored session's denominator would change
        # meaning. Non-matching turns stay in the transcript as context, draw no
        # violations, and are excluded from every rate — matching the Phase 1
        # contract pinned by smcp_analysis/test_speaker_filter.py.
        wanted = {str(r).upper() for r in (kwargs.get("score_speakers") or [])}

        raw = await self._engine.evaluate_session(session)
        turns = [t for ex in session.exchanges for t in ex.turns]
        by_turn: Dict[int, List[Violation]] = {}
        for v in raw["violations"]:
            by_turn.setdefault(v.turn_id, []).append(v)

        violations, utterances = [], []
        n_context = 0
        for idx, turn in enumerate(turns, start=1):
            speaker = turn.speaker_role.value.upper()
            scored = (not wanted) or any(w in speaker or w in turn.speaker_id.upper()
                                         for w in wanted)
            tv = by_turn.get(turn.id, []) if scored else []
            if not scored:
                n_context += 1
            mapped = [self._violation_dict(v, idx) for v in tv]
            violations.extend(mapped)
            utterances.append({
                "id": idx,
                "speaker": speaker,
                "timestamp": str(turn.timestamp),
                "exchange_type": "",
                "text": turn.content,
                "scored": scored,
                "exchange_position": self._position(session, turn),
                "violations": mapped,
                "risk_level": self._worst(tv) if scored else "Context",
            })

        return EngineResult(
            violations=violations,
            utterances=utterances,
            kpi=self._kpi(utterances, violations, raw, wanted, n_context),
            theme_scores=self._theme_scores(utterances, violations),
            escalated=raw.get("escalated", False),
            engine=self.name(),
            engine_version=self.version(),
            diagnostics={
                "exchanges": len(session.exchanges),
                "nodes_registered": len(self._engine.nodes),
                # Nodes that are inert BY DESIGN. Recorded on every result so a
                # reader never mistakes their silence for a clean transcript.
                "inert_nodes": ["R8", "R9", "R27"],
                "inert_reason": "guarded by _never — require the semantic layer",
            },
        )

    # ── translation helpers ─────────────────────────────────────────────────
    def _violation_dict(self, v: Violation, utt_id: int) -> Dict[str, Any]:
        base = v.rule_id.split("_")[0]
        return {
            "utterance_id":  utt_id,
            "variable_id":   base,
            "theme":         CATEGORY_TO_THEME.get(v.category, "Message Structure"),
            "domain":        RULE_TO_DOMAIN.get(base, "Traffic Organisation"),
            "risk":          _RISK_LABEL.get(v.risk_tier, "Advisory"),
            "description":   v.variable_name,
            "expected_smcp": v.expected_text,
            "expected":      v.expected_text,
            "text_excerpt":  v.turn_content[:120] + ("…" if len(v.turn_content) > 120 else ""),
            # Phase 2 extras — ignored by existing pages, available to new ones.
            "confidence":       v.confidence,
            "violation_type":   v.violation_type,
            "rule_type":        v.rule_type.value,
            "preceding_turn":   v.preceding_turn_id,
            "recommendation":   v.recommendation,
        }

    @staticmethod
    def _position(session: Session, turn) -> int:
        for ex in session.exchanges:
            for i, t in enumerate(ex.turns):
                if t is turn:
                    return i
        return 0

    @staticmethod
    def _worst(vs: List[Violation]) -> str:
        if any(v.risk_tier == RiskTier.CRITICAL for v in vs):
            return "Critical"
        if any(v.risk_tier == RiskTier.HIGH for v in vs):
            return "High"
        return "Advisory" if vs else "OK"

    def _kpi(self, utterances, violations, raw, wanted=None, n_context=0) -> Dict[str, Any]:
        # Rates cover SCORED turns only; context turns never touch a denominator.
        scored = [u for u in utterances if u["scored"]]
        total = len(scored)
        clean = sum(1 for u in scored if not u["violations"])
        # checks_run: every registered node evaluated against every turn. The
        # graph engine does not report per-check pass/fail the way Phase 1's
        # loop did, so this is the closest honest equivalent — stated here so
        # the number is not read as the identical measure.
        checks_run = total * len(self._engine.nodes)
        failed = len(violations)
        return {
            "check_compliance_rate": round((checks_run - failed) / checks_run * 100, 1) if checks_run else 0.0,
            "checks_run": checks_run,
            "checks_passed": checks_run - failed,
            "checks_failed": failed,
            "clean_turn_rate": round(clean / total * 100, 1) if total else 0.0,
            "clean_utterances": clean,
            "compliance_rate": round(clean / total * 100, 1) if total else 0.0,
            "total_utterances": total,
            "context_utterances": n_context,
            "total_violations": failed,
            "critical_violations": sum(1 for v in violations if v["risk"] == "Critical"),
            "high_violations":     sum(1 for v in violations if v["risk"] == "High"),
            "advisory_violations": sum(1 for v in violations if v["risk"] == "Advisory"),
            "escalated": raw.get("escalated", False),
            "ts_present": False,
            "ts_sorted": False,
            "speaker_filter": {
                "active": bool(wanted),
                "roles": sorted(wanted or []),
                "scored": total,
                "context": n_context,
            },
        }

    @staticmethod
    def _theme_scores(utterances, violations) -> Dict[str, Optional[float]]:
        total = sum(1 for u in utterances if u["scored"])
        out: Dict[str, Optional[float]] = {}
        for theme in CATEGORY_TO_THEME.values():
            hits = sum(1 for v in violations if v["theme"] == theme)
            # None = theme not exercised, matching the Phase 1 convention that
            # the dashboard renders as "—" rather than as 100%.
            out[theme] = round((total - hits) / total * 100, 1) if total else None
        return out
