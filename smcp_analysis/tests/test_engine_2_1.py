"""Engine 2.1 and 2.2: routing, states kept out of the score, and corrected rules."""
import asyncio

import pytest

from smcp_analysis import graph_engine as ge
from smcp_analysis.adapters.phase2_adapter import Phase2Adapter
from smcp_analysis.dashboard_bridge import analyse_utterances
from smcp_analysis.router import assign_risk, load_policy, route
from smcp_analysis.text_parsing import parse_transcript_text


def rows(*turns):
    return [{"speaker": s, "timestamp": f"00:00:{i:02d}", "utterance": u}
            for i, (s, u) in enumerate(turns)]


def analyse(*turns):
    return analyse_utterances(rows(*turns), mode="phase2")


def found(result, aspect):
    return [v for v in result["violations"] if v["variable_id"] == aspect]


GOOD = [("VESSEL", "Harbour VTS, this is Baltic Star, over"),
        ("VTS", "Baltic Star, this is Harbour VTS, go ahead, over"),
        ("VESSEL", "Harbour VTS, this is Baltic Star. Thank you, out")]


# ── router ──────────────────────────────────────────────────────────────────
def finding(risk, **kw):
    return {"variable_id": "R16", "description": "d", "utterance_text": "u", "speaker": "VTS",
            "utterance_id": 2, "timestamp": "00:00:09", "risk": risk, **kw}


def test_one_critical_finding_escalates_and_says_where():
    r = route([finding("Advisory"), finding("Critical")])
    assert r["status"] == "escalated"
    (a,) = r["alerts"]
    assert (a["aspect_id"], a["utterance"], a["speaker"], a["time"]) == ("R16", "u", "VTS", "00:00:09")


def test_no_critical_finding_does_not_escalate():
    assert route([finding("High")]) == {"status": "scored", "alerts": []}


def test_critical_set_is_switchable():
    paper, engine = load_policy("paper"), load_policy("engine")
    assert assign_risk("R16", "Advisory", paper, False) == "Critical"
    assert assign_risk("R16", "Advisory", engine, False) == "Advisory"
    assert assign_risk("R2", "Critical", paper, False) == "High"
    assert assign_risk("R2", "Critical", paper, True) == "Critical"
    with pytest.raises(ValueError):
        load_policy("nonsense")


def test_escalated_session_has_no_score():
    r = analyse(("VTS", "Baltic Star, this is Harbour VTS, there is a wreck ahead of you, over"),
                ("VESSEL", "Harbour VTS, this is Baltic Star, understood, out"))
    assert r["escalated"] and r["kpi"]["compliance_rate"] is None
    (v,) = found(r, "R11")
    assert v["speaker"] == "VTS" and v["timestamp"] == "00:00:00"


# ── states outside the score ────────────────────────────────────────────────
def test_not_evaluable_aspects_are_reported_not_counted():
    r = analyse(*GOOD)
    listed = set(r["diagnostics"]["not_evaluable"])
    assert {"R34", "R35", "R36"} <= listed
    assert not listed & {v["variable_id"] for v in r["violations"]}


def test_a_crashing_check_is_an_error_not_a_pass(monkeypatch):
    before = analyse(*GOOD)["kpi"]
    async def boom(self, *args):
        raise RuntimeError("boom")
    monkeypatch.setattr(ge.OutNode, "evaluate", boom)
    r = analyse(*GOOD)
    assert "boom" in r["diagnostics"]["errors"][0]["error"]
    assert r["kpi"]["checks_errored"] > 0
    assert r["kpi"]["checks_run"] < before["checks_run"]


def test_serial_and_parallel_agree():
    text = "\n".join(f"{who}: {said}" for who, said in [*GOOD, ("VTS", "ok, there is danger ahead")])
    serial, gathered = (asyncio.run(Phase2Adapter().analyze(text, serial=s)) for s in (True, False))
    assert serial.violations and serial.violations == gathered.violations
    assert serial.kpi == gathered.kpi
    assert serial.diagnostics["node_seconds"]


# ── corrected rules ─────────────────────────────────────────────────────────
def test_pronoun_i_and_x_ray_are_not_misspelled_letters():
    r = analyse(("VESSEL", "Harbour VTS, this is Baltic Star. I have X-ray equipment on board, over"))
    assert not found(r, "R31")


@pytest.mark.parametrize("said", ["My E T A is 1430", "My E.T.A. is 1430", "This is Harbour V T S",
                                  "C P A is 1 mile"])
def test_abbreviations_read_letter_by_letter_are_not_spelling(said):
    assert not found(analyse(("VESSEL", said + ", over")), "R31")


@pytest.mark.parametrize("said", ["Call sign O Z D", "Call sign O J K L", "Berth B"])
def test_plain_letters_in_names_are_still_critical(said):
    r = analyse(("VESSEL", said + ", over"))
    assert found(r, "R31") and r["escalated"]


def test_dangerous_goods_question_is_not_a_hazard():
    r = analyse(("VTS", "Baltic Star, this is Harbour VTS. Do you carry dangerous goods, over"))
    assert not found(r, "R11")


def test_a_correct_mayday_is_not_a_missing_warning():
    r = analyse(("VESSEL", "Mayday, mayday, mayday, this is Baltic Star. I am on fire, over"),
                ("VTS", "Baltic Star, this is Harbour VTS, received mayday, over"),
                ("VESSEL", "Fire in engine room, I require assistance, over"))
    assert not found(r, "R11")


def test_passing_on_someone_elses_hazard_still_needs_warning():
    r = analyse(("VESSEL", "Mayday, this is Baltic Star. I am on fire, over"),
                ("VTS", "All ships, this is Harbour VTS. Vessel on fire at the fairway entrance, out"))
    assert [v["speaker"] for v in found(r, "R11")] == ["VTS"]


def test_missing_out_is_found_when_the_exchange_just_stops():
    assert found(analyse(*GOOD[:2], ("VESSEL", "Harbour VTS, this is Baltic Star, thank you")), "R4")


def test_block_transcript_keeps_every_turn():
    parsed = parse_transcript_text("VTS:\nBaltic Star, go ahead.\nINFORMATION: no traffic.\n\nVESSEL:\nThank you.\n")
    assert [p["speaker"] for p in parsed] == ["VTS", "VESSEL"]
    assert "INFORMATION: no traffic." in parsed[0]["utterance"]


# ── 2.2.0: rules corrected after comparison with the human codes ────────────
def vts(said):
    return analyse(("VESSEL", "Harbour VTS, this is Baltic Star, over"), ("VTS", said))


@pytest.mark.parametrize("said", ["It's correct", "What's your ETA", "You’re in the area", "I'll call"])
def test_every_contraction_counts(said):
    assert found(vts(said), "R18")


def test_possessives_and_wont_are_not_contractions():
    assert not found(vts("The pilot's ladder is on the vessel's port side"), "R18")
    r = vts("I won’t alter course")
    assert found(r, "R17") and not found(r, "R18")


def test_courtesy_is_politeness():
    assert found(vts("Welcome to the area"), "R22")
    assert not found(vts("Pilot boards tomorrow morning at berth 4"), "R22")


@pytest.mark.parametrize("said", ["Thank you.", "Yes.", "67."])
def test_only_an_acknowledgement_can_lack_received(said):
    assert not found(vts(said), "R30")
    assert found(vts("Okay."), "R30")


def test_calls_and_greetings_are_not_complex_sentences():
    assert not found(vts("Baltic Star. Harbour VTS. Good morning. Thank you."), "R15")
    assert not found(vts("Draught 6.28 metres. ETA 11.30."), "R15")
    assert found(vts("Proceed and call when you are close because the berth is occupied"), "R15")


def test_information_check_is_reported_but_not_scored():
    r = vts("Pilotage confirmed at 1100 local time")
    assert "R9" in r["diagnostics"]["not_evaluable"] and not found(r, "R9")
    assert r["diagnostics"]["set_aside_findings"].get("R9") == 1


def test_human_codes_skip_header_rows_and_vessel_turns():
    codes = pytest.importorskip("smcp_analysis.compare_human_codes")   # not published
    ROOT, load, spearman = codes.ROOT, codes.load, codes.spearman
    assert spearman([1, 2, 3], [2, 4, 9]) == 1
    book = ROOT / "maritime_vhf_corpus.xlsx"
    pytest.importorskip("openpyxl")
    if not book.exists():
        pytest.skip("corpus not on this computer")
    ex = load(book)
    assert (len(ex), sum("codes" in t for _, ts in ex for t in ts)) == (103, 294)


# ── 2.3.0: OVER at every handover (switchable), and checks on trial ─────────
HANDOVER = (("VESSEL", "Harbour VTS, this is Baltic Star, over"),
            ("VTS", "Baltic Star, this is Harbour VTS, pilot boards at 1100"),
            ("VESSEL", "Harbour VTS, this is Baltic Star, received, out"))


def test_over_is_expected_at_every_handover(monkeypatch):
    monkeypatch.delenv("OVER_EXPECTED", raising=False)
    r = analyse(*HANDOVER)
    assert [v["utterance_id"] for v in found(r, "R3")] == [2]
    assert r["diagnostics"]["over_expected"] == "every_handover"


def test_over_reading_can_be_switched_back(monkeypatch):
    monkeypatch.setenv("OVER_EXPECTED", "expected_reply")
    r = analyse(*HANDOVER)
    assert not found(r, "R3") and r["diagnostics"]["over_expected"] == "expected_reply"
    monkeypatch.setenv("OVER_EXPECTED", "typo")
    with pytest.raises(ValueError):
        analyse(*HANDOVER)


@pytest.mark.parametrize("said,aspect", [
    ("We recommend you anchor further north", "R8"),
    ("Pilotage confirmed at 1100 local time", "R9"),
    ("Yeah, see you", "R33")])
def test_trial_checks_are_listed_but_never_scored(said, aspect):
    r = vts(said)
    assert not found(r, aspect) and aspect in r["diagnostics"]["not_evaluable"]
    assert aspect in {t["aspect_id"] for t in r["diagnostics"]["trial_findings"]}
