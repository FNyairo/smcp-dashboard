"""
parallel_harness.py — run the Phase 1 and Phase 2 engines side by side.

2026-08-28. Migration step: both engines score the same corpus, nothing
switches over, and the dashboard keeps calling checker.py untouched.

THE DESIGN CONSTRAINT THAT SHAPES THIS FILE
-------------------------------------------
Every bug found in the Phase 2 review failed SILENTLY. A node disabled by a
type mismatch, a node whose applicability guard never passes, and a node with
genuinely nothing to flag all emit exactly the same thing: no violations. A
harness that only counts violations would have scored the broken engine as
"conservative" rather than "broken".

So this harness records, per rule node, four distinct outcomes:

    fired        - evaluated, and raised at least one violation
    clean        - evaluated, applicability satisfied, raised nothing
    not_in_scope - evaluated, but the applicability guard declined the turn
    errored      - raised an exception (counted, never swallowed silently)

A node whose lifetime totals are `fired=0, clean=0, not_in_scope=N` is inert,
not conservative. That distinction is the whole point of running this.

Usage
-----
    python -m smcp_analysis.parallel_harness                  # DigiMar corpus
    python -m smcp_analysis.parallel_harness --path <dir>
    python -m smcp_analysis.parallel_harness --limit 20       # quick check
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import glob
import os
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from smcp_analysis.data_model import RiskTier, RuleType, Session, Turn      # noqa: E402
from smcp_analysis.graph_engine import GraphEngine                          # noqa: E402
from smcp_analysis.preprocessor.exchange_segmenter import TranscriptToSession  # noqa: E402

# Phase 1 engine. Imported lazily-ish so a harness run still works (graph-only)
# if the legacy module is ever removed.
try:
    from smcp_analysis.checker import analyse_utterances as _phase1_analyse
    _PHASE1_AVAILABLE = True
except Exception as _exc:                                   # pragma: no cover
    _PHASE1_AVAILABLE = False
    _PHASE1_IMPORT_ERROR = str(_exc)


# ── Rule correspondence ─────────────────────────────────────────────────────
# Phase 1 rule -> Phase 2 node(s) covering the same WP4.4 variable. Used only
# for reporting; nothing branches on it. Rules with no counterpart are the
# interesting ones and are reported explicitly.
RULE_MAP: Dict[str, List[str]] = {
    "V1.1": ["R2"],           # This is / identify calling station
    "V1.2": ["R1"],           # State addressee
    "V2.1": ["R5"],           # QUESTION marker
    "V2.5": ["R6", "R7", "R8", "R9", "R10", "R11"],   # the six-marker regex, now split
    "V2.7": ["R16"],          # Modal verbs
    "V3.1": ["R15"],          # Simple sentences
    "V4.2": ["R19", "R20", "R22"],   # Roger / Copy that / politeness
    "V4.3": ["R17", "R18"],   # Contractions
    "V5.1": ["R3", "R4"],     # OVER / OUT
    "V5.2": ["R26"],          # Say again
    "V5.3": ["R32"],          # Digits
}
# Phase 2 nodes with NO Phase 1 counterpart — the capability the migration buys.
GRAPH_ONLY = ["R23", "R24", "R25", "R27", "R28", "R29", "R30", "R31",
              "R33", "R34", "R35", "R36", "R37", "R12", "R13", "R14", "R21"]


@dataclass
class NodeTelemetry:
    fired: int = 0
    clean: int = 0
    not_in_scope: int = 0
    errored: int = 0
    violations: int = 0

    @property
    def evaluated(self) -> int:
        return self.fired + self.clean + self.not_in_scope + self.errored

    @property
    def status(self) -> str:
        if self.errored and not self.fired:
            return "ERRORED"
        if self.fired:
            return "active"
        if self.clean:
            return "clean-only"       # ran, in scope, never flagged
        if self.not_in_scope:
            return "INERT"            # guard never passed — not the same as clean
        return "NEVER-RAN"


@dataclass
class Comparison:
    files: int = 0
    turns: int = 0
    exchanges: int = 0
    p1_violations: int = 0
    p2_violations: int = 0
    p1_seconds: float = 0.0
    p2_seconds: float = 0.0
    p1_by_rule: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    p2_by_rule: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    telemetry: Dict[str, NodeTelemetry] = field(default_factory=lambda: defaultdict(NodeTelemetry))
    escalations: int = 0
    rows: List[dict] = field(default_factory=list)
    critical_only_in_p2: List[dict] = field(default_factory=list)


# ── transcript loading ──────────────────────────────────────────────────────
def load_transcript(path: str) -> Tuple[str, List[dict]]:
    """Return (bracket-labelled text for the segmenter, rows for Phase 1).

    DigiMar exchange files use "SPEAKER: text"; the segmenter expects
    "[SPEAKER] text". Both views come from one parse so the two engines
    genuinely see the same turns — the comparison is worthless otherwise.
    """
    lines, rows = [], []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw or ":" not in raw:
                continue
            speaker, _, body = raw.partition(":")
            speaker, body = speaker.strip(), body.strip()
            if not body:
                continue
            lines.append(f"[{speaker}] {body}")
            rows.append({"speaker": speaker, "utterance": body})
    return "\n".join(lines), rows


# ── instrumented graph run ──────────────────────────────────────────────────
async def run_graph_instrumented(session: Session,
                                 engine: GraphEngine,
                                 telemetry: Dict[str, NodeTelemetry]) -> dict:
    """Evaluate every node against every turn, recording WHY each was silent.

    Deliberately does not call GraphEngine.evaluate_session(): that method
    collapses all outcomes into a violation list, which is exactly the
    information loss this harness exists to prevent.
    """
    all_turns = [t for ex in session.exchanges for t in ex.turns]
    violations, escalated = [], False

    for turn in all_turns:
        for rule_id, node in engine.nodes.items():
            tel = telemetry[rule_id]
            try:
                # Was the turn even in scope? Only lexical nodes expose a guard.
                guard = getattr(node, "applies_if", None)
                in_scope = True
                if guard is not None:
                    try:
                        in_scope = bool(guard(turn, session))
                    except Exception:
                        in_scope = True          # fail open; the node decides
                if not in_scope:
                    tel.not_in_scope += 1
                    continue

                found = await node.evaluate(turn, session)
                if found:
                    tel.fired += 1
                    tel.violations += len(found)
                    violations.extend(found)
                    if any(v.risk_tier == RiskTier.CRITICAL for v in found):
                        escalated = True
                else:
                    tel.clean += 1
            except Exception:
                tel.errored += 1

    return {"violations": violations, "escalated": escalated}


# ── main comparison ─────────────────────────────────────────────────────────
def compare(paths: List[str], limit: Optional[int] = None) -> Comparison:
    cmp_ = Comparison()
    engine = GraphEngine()
    converter = TranscriptToSession()
    if limit:
        paths = paths[:limit]

    for path in paths:
        text, rows = load_transcript(path)
        if not rows:
            continue
        cmp_.files += 1
        name = os.path.relpath(path)

        # ── Phase 2 ─────────────────────────────────────────────────────────
        t0 = time.perf_counter()
        session = converter.convert(text, session_id=name)
        p2 = asyncio.run(run_graph_instrumented(session, engine, cmp_.telemetry))
        cmp_.p2_seconds += time.perf_counter() - t0
        cmp_.exchanges += len(session.exchanges)
        cmp_.turns += sum(len(e.turns) for e in session.exchanges)
        cmp_.p2_violations += len(p2["violations"])
        if p2["escalated"]:
            cmp_.escalations += 1
        for v in p2["violations"]:
            cmp_.p2_by_rule[v.rule_id.split("_")[0]] += 1

        # ── Phase 1 ─────────────────────────────────────────────────────────
        p1_count = 0
        if _PHASE1_AVAILABLE:
            t0 = time.perf_counter()
            p1 = _phase1_analyse(rows)
            cmp_.p1_seconds += time.perf_counter() - t0
            p1_count = len(p1["violations"])
            cmp_.p1_violations += p1_count
            for v in p1["violations"]:
                cmp_.p1_by_rule[v["variable_id"]] += 1

        # Critical findings the old engine had no rule for at all.
        for v in p2["violations"]:
            base = v.rule_id.split("_")[0]
            if v.risk_tier == RiskTier.CRITICAL and base in GRAPH_ONLY:
                cmp_.critical_only_in_p2.append({
                    "file": name, "rule": base, "variable": v.variable_name,
                    "turn": v.turn_id, "content": v.turn_content[:120],
                    "expected": v.expected_text[:120],
                })

        cmp_.rows.append({
            "file": name,
            "turns": sum(len(e.turns) for e in session.exchanges),
            "exchanges": len(session.exchanges),
            "phase1_violations": p1_count,
            "phase2_violations": len(p2["violations"]),
            "phase2_escalated": p2["escalated"],
        })

    return cmp_


def scope_audit(paths: List[str], limit: Optional[int] = None) -> None:
    """Report what the corpus can actually EXERCISE, before comparing engines.

    2026-08-28. Added after the first full run: the node telemetry reported
    R23 (read back instructions) as "clean-only", which reads as "ran, found
    nothing wrong". The truth was that the corpus contains no INSTRUCTION-marked
    turns at all, so R23 had zero scope — it returned early inside
    evaluate_with_context, which the per-node telemetry cannot see because
    exchange nodes gate internally rather than through `applies_if`.

    That is the same silent-failure class this harness exists to expose, so the
    corpus itself gets audited too. A rule that finds nothing because the corpus
    cannot exercise it is not evidence the rule works, and is certainly not
    evidence the transcripts are compliant.
    """
    from collections import Counter
    from smcp_analysis.data_model import MessageMarker, SpeakerRole

    conv = TranscriptToSession()
    markers, roles = Counter(), Counter()
    turns = 0
    readback_pairs = 0
    advice_pairs = 0

    for path in (paths[:limit] if limit else paths):
        text, _ = load_transcript(path)
        for ex in conv.convert(text).exchanges:
            for i, t in enumerate(ex.turns):
                turns += 1
                markers[t.message_marker.value if t.message_marker else "(none)"] += 1
                roles[t.speaker_role.value] += 1
                if i and t.speaker_role == SpeakerRole.VESSEL:
                    prev = ex.turns[i - 1]
                    if prev.message_marker == MessageMarker.INSTRUCTION:
                        readback_pairs += 1
                    elif prev.message_marker == MessageMarker.ADVICE:
                        advice_pairs += 1

    W = 78
    print("=" * W)
    print("CORPUS SCOPE AUDIT — what can these transcripts actually exercise?")
    print("=" * W)
    print(f"turns: {turns}")
    print("message markers present:")
    for k, v in markers.most_common():
        print(f"   {k:14s} {v:5d}  ({100 * v / max(turns, 1):5.1f}%)")
    print("speaker roles resolved:")
    for k, v in roles.most_common():
        print(f"   {k:14s} {v:5d}")
    print()
    print(f"R23 scope — vessel turns replying to an INSTRUCTION : {readback_pairs}")
    print(f"R24 scope — vessel turns replying to ADVICE         : {advice_pairs}")
    if readback_pairs == 0:
        print("   !! R23 CANNOT FIRE on this corpus. Any 'no read-back violations'")
        print("      result is a statement about the corpus, not about compliance")
        print("      and not about the rule. Do not report it as a detection rate.")
    print()


def report(c: Comparison) -> None:
    W = 78
    print("=" * W)
    print("PARALLEL ENGINE COMPARISON — Phase 1 (checker.py) vs Phase 2 (graph)")
    print("=" * W)
    if not _PHASE1_AVAILABLE:
        print(f"!! Phase 1 engine unavailable: {_PHASE1_IMPORT_ERROR}")
        print("   Graph-only figures below.\n")
    print(f"files {c.files}   turns {c.turns}   exchanges {c.exchanges}   "
          f"(mean {c.turns / max(c.exchanges, 1):.1f} turns/exchange)")
    print(f"Phase 1 violations : {c.p1_violations:6d}   {c.p1_seconds:6.2f}s")
    print(f"Phase 2 violations : {c.p2_violations:6d}   {c.p2_seconds:6.2f}s")
    print(f"sessions escalated : {c.escalations} of {c.files}")

    print("\n" + "-" * W)
    print("NODE TELEMETRY — 'INERT' means the guard never passed, NOT 'nothing to find'")
    print("-" * W)
    print(f"{'rule':6s} {'status':11s} {'fired':>7s} {'clean':>7s} "
          f"{'no-scope':>9s} {'errors':>7s} {'viols':>7s}")
    for rid in sorted(c.telemetry, key=lambda r: int(r[1:])):
        t = c.telemetry[rid]
        print(f"{rid:6s} {t.status:11s} {t.fired:7d} {t.clean:7d} "
              f"{t.not_in_scope:9d} {t.errored:7d} {t.violations:7d}")

    inert = [r for r, t in c.telemetry.items() if t.status in ("INERT", "NEVER-RAN")]
    errs = [r for r, t in c.telemetry.items() if t.errored]
    if inert:
        print(f"\nINERT / NEVER-RAN ({len(inert)}): {', '.join(sorted(inert, key=lambda r: int(r[1:])))}")
        print("   Expected for R8/R9/R27 (guarded by _never, semantic layer pending)")
        print("   and R33-R35 (audio). Anything else here is a bug, not a finding.")
    if errs:
        print(f"\nERRORING NODES: {', '.join(sorted(errs, key=lambda r: int(r[1:])))}")

    print("\n" + "-" * W)
    print("PER-VARIABLE CORRESPONDENCE")
    print("-" * W)
    print(f"{'WP4.4 via':10s} {'Phase 1':>9s}   {'Phase 2 nodes':30s} {'Phase 2':>9s}")
    for v1, nodes in RULE_MAP.items():
        p2n = sum(c.p2_by_rule.get(n, 0) for n in nodes)
        print(f"{v1:10s} {c.p1_by_rule.get(v1, 0):9d}   {','.join(nodes):30s} {p2n:9d}")

    go = {n: c.p2_by_rule.get(n, 0) for n in GRAPH_ONLY if c.p2_by_rule.get(n, 0)}
    print(f"\nGRAPH-ONLY detections (no Phase 1 rule exists): {sum(go.values())}")
    for n, k in sorted(go.items(), key=lambda kv: -kv[1]):
        print(f"   {n:5s} {k:6d}")

    if c.critical_only_in_p2:
        print("\n" + "-" * W)
        print(f"CRITICAL findings Phase 1 CANNOT detect: {len(c.critical_only_in_p2)}")
        print("-" * W)
        for r in c.critical_only_in_p2[:10]:
            print(f"  [{r['rule']}] {r['file']} turn {r['turn']}")
            print(f"      said     : {r['content']}")
            print(f"      expected : {r['expected']}")
        if len(c.critical_only_in_p2) > 10:
            print(f"  ... and {len(c.critical_only_in_p2) - 10} more")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="Novia MSA exchanges",
                    help="directory of transcript files")
    ap.add_argument("--glob", default="*/EX*.txt")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--csv", default="parallel_comparison.csv")
    args = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(args.path, args.glob)))
    if not paths:
        print(f"No transcripts matched {os.path.join(args.path, args.glob)}")
        return

    scope_audit(paths, args.limit)
    c = compare(paths, args.limit)
    report(c)

    if c.rows:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(c.rows[0].keys()))
            w.writeheader()
            w.writerows(c.rows)
        print(f"\nper-file results -> {args.csv}")


if __name__ == "__main__":
    main()
