"""
dashboard_bridge.py — one synchronous call the Streamlit app can make.

2026-08-28. `dashboard/app.py` called `analyse_utterances(rows, ...)` directly.
This is the drop-in replacement: same signature, same return shape, engine
chosen by ENGINE_MODE (default "phase2").

Three problems this file exists to solve.

1. ASYNC/SYNC. The graph engine is async; Streamlit script execution is not.
   `run_sync()` uses asyncio.run() when no loop is running and falls back to a
   worker thread when one is, so the app cannot deadlock if Streamlit ever
   executes inside a loop.

2. ROWS vs TRANSCRIPT. Phase 1 takes row dicts; the Phase 2 segmenter takes
   labelled text. Rows are rendered to "[speaker] utterance" lines here, once,
   so both engines see identical turns.

3. THE IDENTIFICATION-STANDARD TOGGLE HAS NO PHASE 2 EQUIVALENT — stated
   loudly rather than ignored. The Upload page lets an instructor pick
   "corpus" (THIS IS required on every turn) or "procedural" (opening call
   only). Phase 2's R2 implements the PROCEDURAL reading unconditionally; there
   is no corpus mode in the graph engine. Under phase2 the toggle therefore
   does nothing, and `standard_effective` in the returned dict records what was
   actually applied so a stored session is never mislabelled with a standard it
   was not scored under. The UI reads this to warn the user.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import os
import sys
from typing import Any, Dict, Iterable, List, Optional

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from smcp_analysis.compliance_adapter import ComplianceAdapter, EngineMode


def active_mode() -> str:
    return os.environ.get("ENGINE_MODE", "phase2").lower()


def run_sync(coro):
    """Await `coro` from synchronous Streamlit code, loop or no loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _usable_rows(rows: Iterable[Dict[str, Any]]) -> List[Dict[str, str]]:
    """The rows that carry an utterance, one line of text each."""
    out: List[Dict[str, str]] = []
    for r in rows:
        text = " ".join(str(
            r.get("utterance") or r.get("text") or
            r.get("message") or r.get("transcript") or ""
        ).split())
        if text:
            out.append({
                "speaker": str(r.get("speaker", "") or "").strip() or "UNKNOWN",
                "utterance": text,
                "timestamp": str(r.get("timestamp") or r.get("time")
                                 or r.get("ts") or "").strip(),
            })
    return out


def rows_to_transcript(rows: Iterable[Dict[str, Any]]) -> str:
    """Row dicts -> "[speaker] utterance" lines for the Phase 2 segmenter."""
    return "\n".join(f"[{r['speaker']}] {r['utterance']}" for r in _usable_rows(rows))


def analyse_utterances(rows,
                       *,
                       score_speakers: Optional[Iterable[str]] = None,
                       identification_standard: str = "corpus",
                       mode: Optional[str] = None) -> Dict[str, Any]:
    """Drop-in replacement for smcp_analysis.checker.analyse_utterances.

    Returns the legacy dict every dashboard page already consumes, plus:
        engine, engine_version, engine_mode, standard_effective, diagnostics
    """
    rows = list(rows)
    selected = (mode or active_mode())
    try:
        engine_mode = EngineMode(selected)
    except ValueError:
        engine_mode = EngineMode.PHASE2

    adapter = ComplianceAdapter(mode=engine_mode, quiet=True)

    if engine_mode == EngineMode.PHASE1:
        result = run_sync(adapter.analyze(
            "", rows=rows,
            score_speakers=score_speakers,
            identification_standard=identification_standard,
        ))
        standard_effective = identification_standard
    else:
        result = run_sync(adapter.analyze(
            rows_to_transcript(rows),
            score_speakers=score_speakers,
            # One per transcript line, in order, so every finding can say when.
            timestamps=[r["timestamp"] for r in _usable_rows(rows)],
        ))
        # R2 is procedural-only; see module docstring. Recording what actually
        # ran matters more than honouring a request the engine cannot meet.
        standard_effective = "procedural"

    out = result.as_legacy_dict()
    out.update({
        "engine": result.engine,
        "engine_version": result.engine_version,
        "engine_mode": engine_mode.value,
        "identification_standard": standard_effective,
        "standard_requested": identification_standard,
        "standard_honoured": standard_effective == identification_standard,
        "escalated": result.escalated,
        "alerts": result.diagnostics.get("alerts", []),
        "diagnostics": result.diagnostics,
    })
    return out
