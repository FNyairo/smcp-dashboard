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
from smcp_analysis.router import (
    NOT_IMPLEMENTED, CriticalPolicy, assign_risk, is_distress_traffic,
    ON_TRIAL, load_policy, over_reading, route,
)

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

    def __init__(self, policy: Optional[CriticalPolicy] = None):
        self._over_expected = over_reading()
        self._engine = GraphEngine(over_every_handover=self._over_expected == "every_handover")
        self._converter = TranscriptToSession()
        self._policy = policy or load_policy()
        # Aspects that cannot be judged: no check exists, or the policy says the
        # check is not valid evidence. They are neither passed nor failed.
        self._not_evaluable = (set(NOT_IMPLEMENTED) | self._policy.not_evaluable)
        self._scored_nodes = [r for r in self._engine.nodes
                              if r not in self._not_evaluable
                              and r not in self._policy.unscored]

    def name(self) -> str:
        return "Phase 2 Graph Engine"

    def version(self) -> str:
        return "2.3.0"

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

        timings: Dict[str, float] = {}
        raw = await self._engine.evaluate_session(
            session, serial=bool(kwargs.get("serial")), timings=timings)
        turns = [t for ex in session.exchanges for t in ex.turns]
        times = list(kwargs.get("timestamps") or [])
        if len(times) != len(turns):
            times = [""] * len(turns)      # never attach a time to the wrong turn
        distress = is_distress_traffic(t.content for t in turns)
        scored_nodes = set(self._scored_nodes)
        by_turn: Dict[int, List[Violation]] = {}
        set_aside: Dict[str, int] = {}
        trial: List[Dict[str, Any]] = []
        position = {id(t): i for i, t in enumerate(turns)}
        by_id = {t.id: t for t in turns}
        for v in raw["violations"]:
            aspect = v.rule_id.split("_")[0]
            if aspect in scored_nodes:
                by_turn.setdefault(v.turn_id, []).append(v)
            else:
                set_aside[aspect] = set_aside.get(aspect, 0) + 1
                turn = by_id.get(v.turn_id)
                if aspect in ON_TRIAL and turn is not None and (
                        not wanted or turn.speaker_role.value.upper() in wanted):
                    i = position[id(turn)]
                    trial.append({"aspect_id": aspect, "aspect": v.variable_name,
                                  "utterance": turn.content, "utterance_id": i + 1,
                                  "speaker": turn.speaker_role.value.upper(), "time": times[i]})

        violations, utterances = [], []
        n_context = 0
        for idx, turn in enumerate(turns, start=1):
            role = turn.speaker_role.value.upper()
            # An unrecognised label ("OOW") is still better than "UNKNOWN".
            speaker = role if role != "UNKNOWN" else (turn.speaker_id.upper() or role)
            scored = (not wanted) or any(w in speaker or w in turn.speaker_id.upper()
                                         for w in wanted)
            tv = by_turn.get(turn.id, []) if scored else []
            if not scored:
                n_context += 1
            mapped = [self._violation_dict(v, idx, speaker, times[idx - 1], distress)
                      for v in tv]
            violations.extend(mapped)
            utterances.append({
                "id": idx,
                "speaker": speaker,
                "timestamp": times[idx - 1],
                "exchange_type": "",
                "text": turn.content,
                "scored": scored,
                "exchange_position": self._position(session, turn),
                "violations": mapped,
                "risk_level": self._worst(mapped) if scored else "Context",
            })

        scored_ids = {t.id for t, u in zip(turns, utterances) if u["scored"]}
        errors = [e for e in raw["errors"]
                  if e["rule_id"] in scored_nodes and e["turn_id"] in scored_ids]
        decision = route(violations)
        escalated = decision["status"] == "escalated"
        return EngineResult(
            violations=violations,
            utterances=utterances,
            kpi=self._kpi(utterances, violations, escalated, len(errors), wanted,
                          n_context, any(times)),
            # An escalated session is not scored, by theme or otherwise.
            theme_scores=({t: None for t in CATEGORY_TO_THEME.values()} if escalated
                          else self._theme_scores(utterances, violations)),
            escalated=escalated,
            engine=self.name(),
            engine_version=self.version(),
            diagnostics={
                "exchanges": len(session.exchanges),
                "nodes_registered": len(self._engine.nodes),
                "nodes_scored": len(self._scored_nodes),
                "critical_policy": self._policy.name,
                # (theme, domain) pairs some scored aspect belongs to: the
                # heatmap leaves every other cell empty.
                "judged_cells": sorted({
                    (CATEGORY_TO_THEME[self._engine.nodes[r].category],
                     RULE_TO_DOMAIN.get(r, "Traffic Organisation"))
                    for r in self._scored_nodes}),
                "alerts": decision["alerts"],
                "distress_traffic": distress,
                # Recorded on every result so a reader never mistakes silence
                # for a clean transcript.
                "not_evaluable": {
                    r: NOT_IMPLEMENTED.get(r, "set as not evaluable by the critical policy")
                    for r in sorted(self._not_evaluable, key=lambda r: int(r[1:]))},
                "set_aside_findings": set_aside,
                "trial_findings": trial,
                "over_expected": self._over_expected,
                "errors": raw["errors"],
                "node_seconds": timings,
            },
        )

    # ── translation helpers ─────────────────────────────────────────────────
    def _violation_dict(self, v: Violation, utt_id: int, speaker: str,
                        timestamp: str, distress: bool) -> Dict[str, Any]:
        base = v.rule_id.split("_")[0]
        return {
            "utterance_id":  utt_id,
            "variable_id":   base,
            "theme":         CATEGORY_TO_THEME.get(v.category, "Message Structure"),
            "domain":        RULE_TO_DOMAIN.get(base, "Traffic Organisation"),
            "risk":          assign_risk(base, _RISK_LABEL.get(v.risk_tier, "Advisory"),
                                         self._policy, distress),
            "speaker":       speaker,
            "timestamp":     timestamp,
            "utterance_text": v.turn_content,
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
    def _worst(vs: List[Dict[str, Any]]) -> str:
        for risk in ("Critical", "High"):
            if any(v["risk"] == risk for v in vs):
                return risk
        return "Advisory" if vs else "OK"

    def _kpi(self, utterances, violations, escalated, n_errors, wanted=None,
             n_context=0, ts_present=False) -> Dict[str, Any]:
        # Rates cover SCORED turns only; context turns never touch a denominator.
        scored = [u for u in utterances if u["scored"]]
        total = len(scored)
        clean = sum(1 for u in scored if not u["violations"])
        # checks_run: every aspect that CAN be judged, on every scored turn, less
        # the checks that raised an error. Not-evaluable aspects and errors have
        # no outcome, so they appear in neither the numerator nor the
        # denominator. A check whose guard found the turn out of scope still
        # counts as passed — the graph engine does not report those separately.
        possible = total * len(self._scored_nodes)
        checks_run = possible - n_errors
        failed = len({(v["utterance_id"], v["variable_id"]) for v in violations})
        # Escalated: scoring stops. None, not 0 — there is no score to show.
        rate = lambda num, den: (None if escalated else
                                 round(num / den * 100, 1) if den else 0.0)
        return {
            "scoring_status": "escalated" if escalated else "scored",
            "check_compliance_rate": rate(checks_run - failed, checks_run),
            "checks_not_evaluable": total * len(self._not_evaluable),
            "checks_errored": n_errors,
            "checks_run": checks_run,
            "checks_passed": checks_run - failed,
            "checks_failed": failed,
            "clean_turn_rate": rate(clean, total),
            "clean_utterances": clean,
            "compliance_rate": rate(clean, total),
            "total_utterances": total,
            "context_utterances": n_context,
            "total_violations": len(violations),
            "critical_violations": sum(1 for v in violations if v["risk"] == "Critical"),
            "high_violations":     sum(1 for v in violations if v["risk"] == "High"),
            "advisory_violations": sum(1 for v in violations if v["risk"] == "Advisory"),
            "escalated": escalated,
            "ts_present": ts_present,
            "ts_sorted": False,
            "speaker_filter": {
                "active": bool(wanted),
                "roles": sorted(wanted or []),
                "scored": total,
                "context": n_context,
            },
        }

    def _theme_scores(self, utterances, violations) -> Dict[str, Optional[float]]:
        total = sum(1 for u in utterances if u["scored"])
        out: Dict[str, Optional[float]] = {}
        judged = {CATEGORY_TO_THEME[self._engine.nodes[r].category]
                  for r in self._scored_nodes}
        for theme in CATEGORY_TO_THEME.values():
            if theme not in judged:
                out[theme] = None          # every aspect in it is not evaluable
                continue
            # Turns with at least one deviation, so the score stays within 0-100.
            hits = len({v["utterance_id"] for v in violations if v["theme"] == theme})
            # None = theme not exercised, matching the Phase 1 convention that
            # the dashboard renders as "—" rather than as 100%.
            out[theme] = round((total - hits) / total * 100, 1) if total else None
        return out
