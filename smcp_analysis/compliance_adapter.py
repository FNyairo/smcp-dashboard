"""
compliance_adapter.py — engine selection behind one feature flag.

    ENGINE_MODE = phase2 (default) | phase1 | comparison

2026-08-28. Phase 1 deprecated; Phase 2 is the default, per the migration
decision. Phase 1 is retained as the rollback path and is exercised by the
test-suite so the route stays known-good.

Rollback is a one-line change with no redeploy of code:

    export ENGINE_MODE=phase1        # or set it in .streamlit/secrets.toml

ComparisonAdapter (the third mode) runs BOTH engines on the same transcript
and returns the Phase 2 result with the Phase 1 figures attached under
`diagnostics["comparison"]`. That is the mode to run in production during the
monitoring window: users see Phase 2, and every session silently records what
Phase 1 would have said, which is the drift signal.
"""

from __future__ import annotations

import os
import sys
from enum import Enum
from typing import Any, Dict, Optional

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from smcp_analysis.adapters.phase1_adapter import Phase1Adapter
from smcp_analysis.adapters.phase2_adapter import Phase2Adapter
from smcp_analysis.engine_interface import ComplianceEngine, EngineResult


class EngineMode(Enum):
    PHASE2 = "phase2"          # Default — graph engine
    PHASE1 = "phase1"          # Deprecated fallback (rollback only)
    COMPARISON = "comparison"  # Both, Phase 2 served, Phase 1 recorded


class ComparisonAdapter(ComplianceEngine):
    """Runs both engines; serves Phase 2, records Phase 1 for drift detection."""

    def __init__(self):
        self.phase2 = Phase2Adapter()
        self.phase1 = Phase1Adapter()

    def name(self) -> str:
        return "Comparison (Phase 2 served, Phase 1 recorded)"

    def version(self) -> str:
        return f"{self.phase2.version()}+{self.phase1.version()}"

    async def analyze(self, transcript: str, **kwargs) -> EngineResult:
        result = await self.phase2.analyze(transcript, **kwargs)
        try:
            legacy = await self.phase1.analyze(transcript, **kwargs)
            result.diagnostics["comparison"] = {
                "phase1_violations": len(legacy.violations),
                "phase2_violations": len(result.violations),
                "delta": len(result.violations) - len(legacy.violations),
                "phase1_compliance_rate": legacy.kpi.get("compliance_rate"),
                "phase2_compliance_rate": result.kpi.get("compliance_rate"),
            }
        except Exception as exc:
            # A rollback engine that errors must be visible, not swallowed —
            # this is the path relied on if Phase 2 has to be backed out.
            result.diagnostics["comparison_error"] = str(exc)
        return result


class ComplianceAdapter:
    """Unified adapter with a feature flag for engine selection."""

    def __init__(self, mode: Optional[EngineMode] = None, quiet: bool = False):
        if mode is None:
            env_mode = os.environ.get("ENGINE_MODE", "phase2").lower()
            try:
                self.mode = EngineMode(env_mode)
            except ValueError:
                if not quiet:
                    print(f"Unknown ENGINE_MODE {env_mode!r} — defaulting to phase2.")
                self.mode = EngineMode.PHASE2
        else:
            self.mode = mode

        if self.mode == EngineMode.PHASE1:
            self._engine: ComplianceEngine = Phase1Adapter()
            banner = "Phase 1 MVP Engine — DEPRECATED, rollback only"
        elif self.mode == EngineMode.COMPARISON:
            self._engine = ComparisonAdapter()
            banner = "Comparison mode — Phase 2 served, Phase 1 recorded"
        else:
            self._engine = Phase2Adapter()
            banner = "Phase 2 Graph Engine ACTIVE — 37 nodes, exchange-level"

        if not quiet:
            print(f"[{self.mode.value}] {banner}")

    async def analyze(self, transcript: str, **kwargs) -> EngineResult:
        return await self._engine.analyze(transcript, **kwargs)

    def get_engine_info(self) -> Dict[str, Any]:
        return {
            "mode": self.mode.value,
            "engine": self._engine.name(),
            "version": self._engine.version(),
        }
