"""
test_speaker_filter.py — regression tests for score_speakers= (2026-08-25).

Guards the VTS-only scoring mode added so the scripted VESSEL side of a
practice scenario stops being graded as if the operator had produced it.

Two things these lock in, both of which would be silent if broken:

  1. BACKWARD COMPATIBILITY. analyse_utterances(rows) with no filter must
     behave exactly as before. compliance_rate is persisted in Supabase/SQLite
     and HANDOVER.md requires stored sessions to stay comparable, so a default
     that quietly changed denominators would corrupt history rather than error.

  2. DENOMINATOR HYGIENE. When the filter IS active, excluded turns must leave
     every count alone — checks_run, theme_scores, total_utterances and both
     rates. A filter that suppressed violations but kept the turns in the
     denominator would invent compliance the operator never earned; one that
     kept the violations but dropped the denominator would do the reverse.

Run (Windows/PowerShell — `python3` is a Microsoft Store alias stub there and
will not work; use `python` or the `py` launcher):
      python -m pytest smcp_analysis\test_speaker_filter.py -q
      python smcp_analysis\test_speaker_filter.py       # no pytest needed

Run (macOS/Linux):
      python3 -m pytest smcp_analysis/test_speaker_filter.py -q
      python3 smcp_analysis/test_speaker_filter.py      # no pytest needed
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from smcp_analysis import checker  # noqa: E402

analyse = checker.analyse_utterances


# A four-turn exchange in the shape the scenario corpus uses: the vessel side
# is the scripted prompt, the VTS side is what the operator actually produced.
# Both sides draw violations under the default, which is the point — that is
# the dilution VTS-only mode removes.
DIALOGUE = [
    {"speaker": "VESSEL", "utterance": "Jersey VTS, Jersey VTS. This is MV Viking. Do you read me?"},
    {"speaker": "VTS",    "utterance": "Hear you loud and clear. What is your position and draft?"},
    {"speaker": "VESSEL", "utterance": "Jersey VTS. Position of MV Viking is 49 degrees 11 minutes North. Over."},
    {"speaker": "VTS",    "utterance": "You have permission to enter the traffic lane. What is your next waypoint?"},
]


# ── 1. Default behaviour is unchanged ────────────────────────────────────────

def test_default_scores_every_turn():
    res = analyse(DIALOGUE)
    assert all(u["scored"] for u in res["utterances"])
    assert res["kpi"]["total_utterances"] == 4
    assert res["kpi"]["context_utterances"] == 0


def test_default_reports_filter_inactive():
    res = analyse(DIALOGUE)
    assert res["speaker_filter"]["active"] is False
    assert res["speaker_filter"]["roles"] == []


def test_explicit_none_matches_bare_call():
    """score_speakers=None must be indistinguishable from omitting it."""
    a = analyse(DIALOGUE)["kpi"]
    b = analyse(DIALOGUE, score_speakers=None)["kpi"]
    assert a == b


# ── 2. Filter excludes the vessel side from scoring, not from the record ─────

def test_vessel_turns_kept_but_unscored():
    res = analyse(DIALOGUE, score_speakers={"VTS"})
    # All four turns still present and in order — the transcript stays readable.
    assert [u["speaker"] for u in res["utterances"]] == ["VESSEL", "VTS", "VESSEL", "VTS"]
    vessel = [u for u in res["utterances"] if u["speaker"] == "VESSEL"]
    assert all(u["scored"] is False for u in vessel)
    assert all(u["violations"] == [] for u in vessel)
    assert all(u["risk_level"] == "Context" for u in vessel)


def test_vts_turns_still_scored():
    res = analyse(DIALOGUE, score_speakers={"VTS"})
    vts = [u for u in res["utterances"] if u["speaker"] == "VTS"]
    assert all(u["scored"] is True for u in vts)
    assert any(u["violations"] for u in vts), "VTS turns should still draw flags"


def test_no_violation_originates_from_an_excluded_turn():
    res = analyse(DIALOGUE, score_speakers={"VTS"})
    scored_ids = {u["id"] for u in res["utterances"] if u["scored"]}
    assert all(v["utterance_id"] in scored_ids for v in res["violations"])


# ── 3. Denominators follow the filter ────────────────────────────────────────

def test_excluded_turns_leave_checks_run_untouched():
    """checks_run must count only rules that actually ran."""
    full = analyse(DIALOGUE)["kpi"]["checks_run"]
    vts  = analyse(DIALOGUE, score_speakers={"VTS"})["kpi"]["checks_run"]
    assert vts < full, "excluded turns must not contribute checks"

    # And it must equal analysing the VTS turns alone with no filter at all —
    # the filter changes which turns are assessed, never how one is assessed.
    only_vts = [r for r in DIALOGUE if r["speaker"] == "VTS"]
    assert vts == analyse(only_vts)["kpi"]["checks_run"]


def test_filtered_rates_match_analysing_vts_rows_alone():
    filtered = analyse(DIALOGUE, score_speakers={"VTS"})["kpi"]
    alone    = analyse([r for r in DIALOGUE if r["speaker"] == "VTS"])["kpi"]
    for key in ("check_compliance_rate", "checks_passed", "checks_failed",
                "clean_turn_rate", "compliance_rate", "total_utterances",
                "total_violations", "critical_violations", "high_violations",
                "advisory_violations"):
        assert filtered[key] == alone[key], f"{key} diverged: {filtered[key]} vs {alone[key]}"


def test_theme_scores_ignore_excluded_turns():
    filtered = analyse(DIALOGUE, score_speakers={"VTS"})["theme_scores"]
    alone    = analyse([r for r in DIALOGUE if r["speaker"] == "VTS"])["theme_scores"]
    assert filtered == alone


def test_context_turns_counted_separately():
    res = analyse(DIALOGUE, score_speakers={"VTS"})
    assert res["kpi"]["total_utterances"] == 2
    assert res["kpi"]["context_utterances"] == 2
    assert res["speaker_filter"] == {
        "active": True, "roles": ["VTS"], "scored": 2, "context": 2,
    }


# ── 4. Speaker label variants ────────────────────────────────────────────────

def test_matches_real_world_vts_label_variants():
    """Labels are not standardised across corpus, scenarios and free-text uploads."""
    for label in ["VTS", "vts", "Station VTS", "Jersey VTS", "VTSO", "VTS/PILOT"]:
        res = analyse([{"speaker": label, "utterance": "Test turn."}],
                      score_speakers={"VTS"})
        assert res["utterances"][0]["scored"] is True, f"{label!r} should match VTS"


def test_does_not_match_vessel_side_labels():
    for label in ["VESSEL", "OOW", "MV Viking", "PILOT"]:
        res = analyse([{"speaker": label, "utterance": "Test turn."}],
                      score_speakers={"VTS"})
        assert res["utterances"][0]["scored"] is False, f"{label!r} should not match VTS"


# ── 5. Nothing matched is a reportable state, not a score ────────────────────

def test_unlabelled_upload_is_detectable():
    """A file with no speaker column must not silently produce a rate.

    scored == 0 is the signal the UI warns on. Without it the caller sees
    0.0% and cannot tell a badly-performing operator from a mislabelled file.
    """
    res = analyse([{"utterance": "A turn with no speaker column at all."}],
                  score_speakers={"VTS"})
    assert res["speaker_filter"]["active"] is True
    assert res["speaker_filter"]["scored"] == 0
    assert res["kpi"]["checks_run"] == 0
    assert res["utterances"][0]["scored"] is False


def test_empty_input_still_safe():
    res = analyse([], score_speakers={"VTS"})
    assert res["utterances"] == []
    assert res["kpi"]["total_utterances"] == 0
    assert res["kpi"]["check_compliance_rate"] == 0.0


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL  {name}: {exc}")
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
