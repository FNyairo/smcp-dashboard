"""
phase1_adapter.py — the legacy checker behind the common EngineResult contract.

DEPRECATED as the default (2026-08-28), retained as the rollback path. A
rollback route that has never been executed is not a rollback route, so this
adapter is exercised by the test-suite alongside Phase 2 rather than being left
to rot until the day it is needed.

`checker.analyse_utterances` already returns the dashboard's native shape, so
this adapter is mostly a pass-through. Its one real job is parsing a
bracket-labelled transcript into the row dicts the Phase 1 engine expects, so
both engines can be handed the identical input string.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any, Dict, List

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from smcp_analysis.checker import analyse_utterances
from smcp_analysis.engine_interface import ComplianceEngine, EngineResult

_LABEL = re.compile(r'^\s*(?:\[([^\]]+)\]|([A-Za-z /]{2,20}):)\s*(.*)$')


def transcript_to_rows(transcript: str) -> List[Dict[str, str]]:
    """Accept "[VTS] text" or "VTS: text"; emit Phase 1 row dicts."""
    rows: List[Dict[str, str]] = []
    for line in transcript.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _LABEL.match(line)
        if m:
            speaker = (m.group(1) or m.group(2) or "UNKNOWN").strip()
            body = m.group(3).strip()
        else:
            speaker, body = "UNKNOWN", line
        if body:
            rows.append({"speaker": speaker, "utterance": body})
    return rows


class Phase1Adapter(ComplianceEngine):
    """MVP rule engine — 11 rules, per-turn only. Rollback path."""

    def name(self) -> str:
        return "Phase 1 MVP Engine (deprecated)"

    def version(self) -> str:
        return "1.0.0"

    async def analyze(self, transcript: str, **kwargs) -> EngineResult:
        rows = kwargs.get("rows") or transcript_to_rows(transcript)
        raw = analyse_utterances(
            rows,
            score_speakers=kwargs.get("score_speakers"),
            identification_standard=kwargs.get("identification_standard", "corpus"),
        )
        kpi = dict(raw["kpi"])
        kpi["ts_present"] = raw.get("ts_present", False)
        kpi["ts_sorted"] = raw.get("ts_sorted", False)
        kpi["speaker_filter"] = raw.get("speaker_filter", {})
        return EngineResult(
            violations=raw["violations"],
            utterances=raw["utterances"],
            kpi=kpi,
            theme_scores=raw.get("theme_scores", {}) or {},
            escalated=any(v["risk"] == "Critical" for v in raw["violations"]),
            engine=self.name(),
            engine_version=self.version(),
            diagnostics={"rules": 11, "exchange_level": False},
        )
