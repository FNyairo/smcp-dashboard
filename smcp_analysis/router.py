"""
router.py — what happens to the findings: score the session, or stop and alert.

    findings --+-- any critical --> ESCALATED  no score; aspect, words, speaker, time
               +-- none ----------> SCORED     normal rates

Everything here is a pure function of its arguments: no engine, no Streamlit, no
clock. Which aspects are critical is CONFIGURATION (critical_policy.json), not
code, because that is a judgement for the authors and the domain expert. Set
the environment variable CRITICAL_POLICY to try another set without editing it.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, FrozenSet, Iterable, List, Optional

POLICY_FILE = Path(__file__).resolve().parent / "critical_policy.json"

# Aspects with no working check behind them. They return nothing on every input,
# which must never be read as "passed".
NOT_IMPLEMENTED: Dict[str, str] = {
    "R8":  "Advice marker: on trial, too few human codes to check it against",
    # R9 has a check (engine 2.2.0) that is held out of the score: on conversations
    # it was not written from, its agreement with the human codes was kappa 0.59,
    # under the 0.6 set beforehand.
    "R9":  "Information marker: on trial, the check does not yet agree well enough with human coders",
    "R14": "Subject-verb-object order: no parser yet",
    "R21": "Local language: no language identification yet",
    "R27": "Read back (requester): needs meaning, not wording",
    "R33": "Formality: on trial, no human codes to check it against",
    "R34": "Pace: needs the audio signal",
    "R35": "Clarity: needs the audio signal",
}

# These have a check whose findings are shown but never scored.
ON_TRIAL = ("R8", "R9", "R33")

OVER_READINGS = ("every_handover", "expected_reply")


def over_reading(path: Path = POLICY_FILE) -> str:
    """When is OVER expected? "over_expected" in critical_policy.json, or the
    environment variable OVER_EXPECTED. "expected_reply" is the 2.2.0 reading."""
    value = os.environ.get("OVER_EXPECTED") or json.loads(
        Path(path).read_text(encoding="utf-8")).get("over_expected", OVER_READINGS[0])
    if value not in OVER_READINGS:
        raise ValueError(f"Unknown reading {value!r}; choose from {OVER_READINGS}")
    return value


_DISTRESS = re.compile(r"\b(?:mayday|pan[\s-]?pan|distress|urgency)\b", re.IGNORECASE)


@dataclass(frozen=True)
class CriticalPolicy:
    name: str
    critical: FrozenSet[str]
    critical_in_distress: FrozenSet[str] = frozenset()
    not_evaluable: FrozenSet[str] = frozenset()
    unscored: FrozenSet[str] = frozenset()

    def is_critical(self, aspect: str, distress: bool) -> bool:
        return aspect in self.critical or (distress and aspect in self.critical_in_distress)


def load_policy(name: Optional[str] = None, path: Path = POLICY_FILE) -> CriticalPolicy:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    name = name or os.environ.get("CRITICAL_POLICY") or cfg["active"]
    if name not in cfg["policies"]:
        raise ValueError(f"Unknown critical policy {name!r}; "
                         f"choose from {sorted(cfg['policies'])}")
    p = cfg["policies"][name]
    pick = lambda key: frozenset(p.get(key, []))
    return CriticalPolicy(name, pick("critical"), pick("critical_in_distress"),
                          pick("not_evaluable"), pick("unscored"))


def is_distress_traffic(texts: Iterable[str]) -> bool:
    """Distress or urgency traffic, by its own proword (MAYDAY, PAN-PAN)."""
    return any(_DISTRESS.search(t) for t in texts)


def assign_risk(aspect: str, engine_risk: str, policy: CriticalPolicy, distress: bool) -> str:
    """Final risk label. An aspect the engine calls Critical but the policy does
    not becomes High; otherwise the engine's own tier stands."""
    if policy.is_critical(aspect, distress):
        return "Critical"
    return "High" if engine_risk == "Critical" else engine_risk


def route(findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Findings (already carrying their final risk) -> the routing decision."""
    alerts = [{
        "aspect_id": f["variable_id"],
        "aspect":    f["description"],
        "utterance": f["utterance_text"],
        "utterance_id": f["utterance_id"],
        "speaker":   f["speaker"],
        "time":      f["timestamp"],
        "expected":  f.get("expected_smcp", ""),
    } for f in findings if f["risk"] == "Critical"]
    return {"status": "escalated" if alerts else "scored", "alerts": alerts}
