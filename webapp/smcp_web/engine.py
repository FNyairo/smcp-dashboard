"""The only module that touches the engine. Nothing here changes a finding."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from . import schemas as s


# What decides a finding. Transcription, storage and tests are not in it, so the
# fingerprint is the same on a server, where those files are left out.
CORE = ("__init__.py", "checker.py", "compliance_adapter.py", "dashboard_bridge.py", "data_model.py",
        "engine_interface.py", "graph_engine.py", "router.py")
CORE_FOLDERS = ("adapters", "preprocessor")


def fingerprint(root: Path) -> str:
    paths = [root / n for n in CORE] + [p for f in CORE_FOLDERS for p in (root / f).rglob("*.py")]
    h = hashlib.sha256()
    for p in sorted(paths, key=lambda p: p.relative_to(root).as_posix()):
        rel = p.relative_to(root).as_posix()
        if p.exists() and "test" not in rel:
            h.update(rel.encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


class Engine:
    def __init__(self, engine_dir: Path):
        if str(engine_dir) not in sys.path:
            sys.path.insert(0, str(engine_dir))
        from smcp_analysis import dashboard_bridge, router
        from smcp_analysis.adapters.phase2_adapter import Phase2Adapter
        loaded = Path(dashboard_bridge.__file__).resolve().parents[1]
        if loaded != engine_dir:
            raise RuntimeError(f"Engine loaded from {loaded}, not {engine_dir}")
        self._analyse = dashboard_bridge.analyse_utterances
        self._router = router
        # Policy and versions are fixed for the life of the process, so every
        # result of one run carries the same provenance.
        self._adapter = Phase2Adapter()
        self._policy = router.load_policy()
        self.provenance = s.Provenance(
            engine_version=self._adapter.version(),
            engine_sha256=fingerprint(engine_dir / "smcp_analysis"),
            critical_policy=self._policy.name,
            critical_aspects=sorted(self._policy.critical, key=lambda r: int(r[1:])),
            policy_sha256=hashlib.sha256(router.POLICY_FILE.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            # Engines before 2.3.0 (the paper's 2.1.0 included) have one fixed reading.
            over_expected=(router.over_reading() if hasattr(router, "over_reading") else "expected_reply"),
        )

    def raw(self, rows, score_speakers=None) -> dict:
        return self._analyse(rows, score_speakers=score_speakers, mode="phase2")

    def analyse(self, req: s.AnalysisRequest) -> s.AnalysisResult:
        r = self.raw([t.model_dump() for t in req.turns], req.score_speakers)
        k = r["kpi"]
        return s.AnalysisResult(
            status="escalated" if r["escalated"] else "scored",
            score=k["check_compliance_rate"],
            alerts=[s.Alert(aspect_id=a["aspect_id"], aspect=a["aspect"], turn=a["utterance_id"],
                            speaker=a["speaker"], time=a["time"], utterance=a["utterance"],
                            expected=a["expected"]) for a in r["alerts"]],
            findings=[s.Finding(aspect_id=v["variable_id"], aspect=v["description"], theme=v["theme"],
                                risk=v["risk"], turn=v["utterance_id"], speaker=v["speaker"],
                                time=v["timestamp"], utterance=v["utterance_text"],
                                expected=v["expected_smcp"], method=v["rule_type"],
                                fixed_confidence=v["confidence"]) for v in r["violations"]],
            checks=s.Checks(run=k["checks_run"], passed=k["checks_passed"], failed=k["checks_failed"],
                            errored=k["checks_errored"], not_evaluable=k["checks_not_evaluable"]),
            not_evaluable=r["diagnostics"]["not_evaluable"],
            errors=[dict(e) for e in r["diagnostics"]["errors"]],
            provenance=self.provenance,
        )

    def info(self) -> s.EngineInfo:
        p, out = self._policy, []
        on_trial = getattr(self._router, "ON_TRIAL", ())
        off = set(self._router.NOT_IMPLEMENTED) | p.not_evaluable
        nodes = self._adapter._engine.nodes
        for rid in sorted(nodes, key=lambda r: int(r[1:])):
            state = ("on_trial" if rid in on_trial else "not_evaluable" if rid in off
                     else "unscored" if rid in p.unscored else "scored")
            critical = ("always" if rid in p.critical else
                        "in_distress" if rid in p.critical_in_distress else "no")
            out.append(s.Aspect(id=rid, name=nodes[rid].variable_name,
                                method=nodes[rid].rule_type.value, state=state, critical=critical))
        return s.EngineInfo(provenance=self.provenance, aspects=out)
