"""
engine_interface.py — the contract both engines satisfy.

2026-08-28. The dashboard cannot call the graph engine directly: the two
engines return incompatible shapes.

    Phase 1 (checker.analyse_utterances) ->
        utterances, violations, kpi, theme_scores, ts_present, ts_sorted,
        speaker_filter, identification_standard        (dicts throughout)

    Phase 2 (GraphEngine.evaluate_session) ->
        violations, escalated                          (Violation dataclasses)

`dashboard/app.py` feeds its result to `_build_session_data()`, which reads
kpi["checks_run"], utterance["risk_level"], violation["variable_id"],
violation["domain"], violation["theme"] and more. None of those exist on the
Phase 2 side, and nothing in the graph engine maps a RuleCategory to the seven
dashboard themes or to an IALA V-103 domain.

`EngineResult` is that missing common shape. Both adapters produce it, so the
dashboard can be switched between engines without any page knowing which one
ran — and, more importantly, without a mis-mapped theme silently redistributing
the compliance heatmap.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class EngineResult:
    """Engine-agnostic analysis result.

    `violations` and `utterances` are plain dicts in the Phase 1 vocabulary,
    because that is what every dashboard page already reads. The Phase 2
    adapter translates its dataclasses into this shape rather than the
    dashboard learning a second one.
    """
    violations: List[Dict[str, Any]] = field(default_factory=list)
    utterances: List[Dict[str, Any]] = field(default_factory=list)
    kpi: Dict[str, Any] = field(default_factory=dict)
    theme_scores: Dict[str, Optional[float]] = field(default_factory=dict)
    escalated: bool = False
    engine: str = ""
    engine_version: str = ""
    # Diagnostics that have no Phase 1 equivalent — nodes that ran, nodes that
    # were out of scope, exchange count. Carried so a silent no-op stays
    # visible rather than looking like a clean transcript.
    diagnostics: Dict[str, Any] = field(default_factory=dict)

    def as_legacy_dict(self) -> Dict[str, Any]:
        """The exact dict shape `dashboard/app.py` already consumes."""
        return {
            "utterances": self.utterances,
            "violations": self.violations,
            "kpi": self.kpi,
            "theme_scores": self.theme_scores,
            "ts_present": self.kpi.get("ts_present", False),
            "ts_sorted": self.kpi.get("ts_sorted", False),
            "speaker_filter": self.kpi.get("speaker_filter", {
                "active": False, "roles": [], "scored": 0, "context": 0}),
            "theme_results": None,
        }


class ComplianceEngine(ABC):
    """Interface implemented by Phase1Adapter and Phase2Adapter."""

    @abstractmethod
    async def analyze(self, transcript: str, **kwargs) -> EngineResult:
        ...

    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def version(self) -> str:
        ...
