"""
test_identification_standard.py — regression tests for V1.1's two readings.

Background (full evidence in the IDENTIFICATION_STANDARDS block in checker.py):
V1.1 has two defensible readings and the project's data supports one while
general SMCP procedure supports the other.

  "corpus"     — the annotated corpus's coding standard: the literal THIS IS
                 proword required on every turn. 0 of the 397 gold turns
                 contain "this is"; 294 are coded violations and all 103 coded
                 compliant are bare placeholder tokens. The coders had an "n/a"
                 value available for turns where identification did not apply
                 and did not use it on continuations.
  "procedural" — the SMCP calling format: identification required on the
                 initial call and the answering turn, with addressee +
                 calling-station accepted in place of the proword.

THE MOST IMPORTANT TEST HERE is test_default_is_corpus_standard and the
behavioural tests that pin it. V1.1's published F1 of 0.998 was measured under
"corpus"; if the default ever silently flips, every stored compliance_rate and
every published eval number starts describing a rule that is not the one
running. The flag exists to make the choice visible, not to change the default.

Run (Windows/PowerShell — `python3` is a Microsoft Store alias stub there and
will not work; use `python` or the `py` launcher):
      python -m pytest smcp_analysis\test_identification_standard.py -q
      python smcp_analysis\test_identification_standard.py

Run (macOS/Linux):
      python3 -m pytest smcp_analysis/test_identification_standard.py -q
      python3 smcp_analysis/test_identification_standard.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from smcp_analysis import checker  # noqa: E402

analyse = checker.analyse_utterances


def _v11(res):
    """V1.1 flags per turn, as a list of bools in turn order."""
    return [any(v["variable_id"] == "V1.1" for v in u["violations"])
            for u in res["utterances"]]


# Scenario 20, the turn sequence that prompted this work. Turns 4 and 5 name
# both stations but omit the proword: violations under "corpus", clean under
# "procedural".
SC020 = [
    {"speaker": "VESSEL", "utterance": "Jersey VTS, Jersey VTS. This is MV Viking. Do you read me?"},
    {"speaker": "VTS",    "utterance": "Motor vessel Viking, this is Jersey VTS. I read you well. Question: What is your position?"},
    {"speaker": "VESSEL", "utterance": "Jersey VTS. This is MV Viking. Position is 49 degrees 11 minutes North. Over."},
    {"speaker": "VTS",    "utterance": "Motor vessel Viking, Jersey VTS. You are authorized to enter traffic lane. Over."},
    {"speaker": "VESSEL", "utterance": "Jersey VTS. MV Viking is proceeding to traffic lane. Out."},
]


# ── 1. The default must not move ─────────────────────────────────────────────

def test_default_is_corpus_standard():
    assert analyse(SC020)["identification_standard"] == "corpus"


def test_default_matches_explicit_corpus():
    """Omitting the argument must be indistinguishable from passing "corpus"."""
    assert analyse(SC020)["kpi"] == analyse(SC020, identification_standard="corpus")["kpi"]


def test_corpus_standard_requires_proword_on_every_turn():
    """The behaviour V1.1's 0.998 gold F1 was measured against."""
    flags = _v11(analyse(SC020, identification_standard="corpus"))
    # Turns 1-3 carry "this is"; turns 4-5 do not and are flagged, continuation
    # or not. This is the coders' standard, not an accident.
    assert flags == [False, False, False, True, True]


def test_corpus_standard_ignores_exchange_position():
    """A late turn with the proword passes; an early one without it fails."""
    rows = [{"speaker": "VTS", "utterance": "Copy that."},
            {"speaker": "VTS", "utterance": "Copy that."},
            {"speaker": "VTS", "utterance": "Jersey VTS, this is MV Viking. Over."}]
    assert _v11(analyse(rows, identification_standard="corpus")) == [True, True, False]


# ── 2. Procedural standard ───────────────────────────────────────────────────

def test_procedural_accepts_addressee_plus_callsign():
    """"Motor vessel Viking, Jersey VTS." identifies both parties."""
    flags = _v11(analyse(SC020, identification_standard="procedural"))
    assert flags == [False] * 5


def test_procedural_exempts_established_exchange():
    """From the third turn on, identification is not required at all."""
    rows = [{"speaker": "VESSEL", "utterance": "Jersey VTS. This is MV Viking. Over."},
            {"speaker": "VTS",    "utterance": "MV Viking, this is Jersey VTS. Over."},
            {"speaker": "VESSEL", "utterance": "Copy that."}]      # position 2
    assert _v11(analyse(rows, identification_standard="procedural")) == [False, False, False]


def test_procedural_still_flags_an_unidentified_opening():
    """Relaxing continuations must not relax the opening call."""
    rows = [{"speaker": "VESSEL", "utterance": "Copy that."},
            {"speaker": "VTS",    "utterance": "Information received. Over."}]
    assert _v11(analyse(rows, identification_standard="procedural")) == [True, True]


def test_procedural_requires_designator_in_the_opening_clause():
    """A vessel named deep in the body is not self-identification.

    "Be aware of vessel Mike November" reports traffic; it does not identify
    the speaker. Without the first-clause bound this would pass and quietly
    reintroduce false negatives.
    """
    rows = [{"speaker": "VTS",
             "utterance": "Standby on channel one six. Be aware of vessel Mike November coming into port."}]
    assert _v11(analyse(rows, identification_standard="procedural")) == [True]


# ── 3. Exchange position bookkeeping ─────────────────────────────────────────

def test_exchange_id_restarts_positions():
    """Two exchanges in one upload: the second opening must still be checked."""
    rows = [
        {"speaker": "VESSEL", "utterance": "Jersey VTS. This is MV Viking. Over.", "exchange_id": "A"},
        {"speaker": "VTS",    "utterance": "MV Viking, this is Jersey VTS. Over.", "exchange_id": "A"},
        {"speaker": "VESSEL", "utterance": "Copy that.",                           "exchange_id": "A"},
        {"speaker": "VESSEL", "utterance": "Copy that.",                           "exchange_id": "B"},
    ]
    flags = _v11(analyse(rows, identification_standard="procedural"))
    #  A: pos 0,1,2 -> opening ok, reply ok, continuation exempt
    #  B: pos 0     -> a fresh opening that identifies nobody, still flagged
    assert flags == [False, False, False, True]
    assert [u["exchange_position"] for u in
            analyse(rows, identification_standard="procedural")["utterances"]] == [0, 1, 2, 0]


def test_position_counts_unscored_turns():
    """A VTS reply is position 1 even when the vessel turn is filtered out.

    If the speaker filter removed vessel turns from the position count, the VTS
    reply would look like the opening call and be judged by the wrong rule.
    """
    res = analyse(SC020, score_speakers={"VTS"}, identification_standard="procedural")
    assert [u["exchange_position"] for u in res["utterances"]] == [0, 1, 2, 3, 4]


# ── 4. A typo must not silently pick a standard ──────────────────────────────

def test_unknown_standard_raises():
    """Falling back to a default would report against a standard nobody chose."""
    for bad in ("Corpus", "smcp", "", None):
        try:
            analyse(SC020, identification_standard=bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} should have raised ValueError")


def test_standard_is_reported_in_output():
    """So an exported report can never be compared across standards blind."""
    assert analyse(SC020, identification_standard="procedural")["identification_standard"] == "procedural"


# ── 5. The two standards are genuinely different ─────────────────────────────

def test_standards_disagree_on_this_corpus():
    """Guards against the flag being wired up but inert."""
    a = sum(_v11(analyse(SC020, identification_standard="corpus")))
    b = sum(_v11(analyse(SC020, identification_standard="procedural")))
    assert a > b, "procedural should flag strictly fewer turns on this sample"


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
