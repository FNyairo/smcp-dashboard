"""Recording -> rows: the parts that need no model, no network and no audio."""
import math

from smcp_analysis.audio_transcription import (
    clock, elevenlabs_turns, suggest_vts, turns_to_rows,
)
from smcp_analysis.audio_worker import build_turns


def words(text, start, step=0.3):
    return [{"word": " " + w, "start": start + i * step, "end": start + (i + 1) * step,
             "probability": 0.9} for i, w in enumerate(text.split())]


def test_turns_split_where_the_speaker_changes():
    w = words("Harbour VTS this is Star over", 0) + words("Star this is Harbour VTS", 4)
    turns = build_turns(w, [{"start": 0, "end": 3, "speaker": 7},
                            {"start": 4, "end": 8, "speaker": 2}])
    assert [(t["speaker"], t["utterance"]) for t in turns] == [
        ("SPEAKER 1", "Harbour VTS this is Star over"),
        ("SPEAKER 2", "Star this is Harbour VTS")]
    assert turns[1]["start"] == 4 and turns[0]["confidence"] == 0.9


def test_over_ends_a_transmission_even_for_one_voice():
    w = words("this is Star over", 0) + words("go ahead", 1.6)
    turns = build_turns(w, [{"start": 0, "end": 9, "speaker": 0}])
    assert [t["utterance"] for t in turns] == ["this is Star over", "go ahead"]


def test_words_are_never_rewritten():
    said = "okay er my ETA is fourteen thirty"
    turns = build_turns(words(said, 0), [{"start": 0, "end": 9, "speaker": 0}])
    assert turns[0]["utterance"] == said


def test_vts_is_suggested_only_from_self_identification():
    a = {"speaker": "SPEAKER 1", "utterance": "Harbour VTS, this is Baltic Star, over"}
    b = {"speaker": "SPEAKER 2", "utterance": "Baltic Star, this is Harbour VTS, over"}
    assert suggest_vts([a, b]) == "SPEAKER 2"
    assert suggest_vts([{"speaker": "SPEAKER 1", "utterance": "go ahead"},
                        {"speaker": "SPEAKER 2", "utterance": "thank you"}]) is None


def test_rows_look_like_an_uploaded_transcript():
    turns = [{"speaker": "SPEAKER 1", "start": 65.4, "utterance": " Go ahead "},
             {"speaker": "SPEAKER 1", "start": 70, "utterance": "  "}]
    rows = turns_to_rows(turns, {"SPEAKER 1": "VTS"})
    assert rows == [{"speaker": "VTS", "timestamp": clock(65.4), "utterance": "Go ahead"}]


def test_elevenlabs_words_become_the_same_turns():
    def w(text, start, spk):
        return {"type": "word", "text": text, "start": start, "end": start + 0.2,
                "speaker_id": spk, "logprob": math.log(0.5)}
    turns = elevenlabs_turns([w("Go", 0, "a"), {"type": "spacing", "text": " "},
                              w("ahead", 0.3, "a"), {"type": "audio_event", "text": "(hiss)"},
                              w("Thanks", 2, "b")])
    assert [(t["speaker"], t["utterance"], t["confidence"]) for t in turns] == [
        ("SPEAKER 1", "Go ahead", 0.5), ("SPEAKER 2", "Thanks", 0.5)]


def test_a_lone_over_belongs_to_the_turn_before_it():
    w = words("reduce speed", 0) + words("Over.", 2) + words("okay over", 4)
    turns = build_turns(w, [{"start": 0, "end": 1, "speaker": 0},
                            {"start": 2, "end": 5, "speaker": 1}])
    assert [(t["speaker"], t["utterance"]) for t in turns] == [
        ("SPEAKER 1", "reduce speed Over."), ("SPEAKER 2", "okay over")]


# ── Gemini Transcribe 1 ─────────────────────────────────────────────────────
def _gemini_body(*turns):
    words, clock_ = [], 0.0
    for who, text in turns:
        for w in text.split():
            words.append({"type": "word_info", "text": w, "speaker": who,
                          "start_offset": f"{clock_:.3f}s", "end_offset": f"{clock_ + .3:.3f}s"})
            clock_ += .35
        clock_ += 2
    return {"status": "completed", "steps": [{"content": [{"type": "text", "annotations": words}]}]}


def test_gemini_words_become_the_same_turns_unchanged():
    from smcp_analysis.audio_transcription import gemini_turns
    said = [("spk_1", "You should call Coast VTS. Over."), ("spk_2", "Er, say again. Over.")]
    turns = gemini_turns(_gemini_body(*said))
    assert [t["utterance"] for t in turns] == [x for _, x in said]
    assert len({t["speaker"] for t in turns}) == 2
    assert all(t["confidence"] is None for t in turns)
    assert gemini_turns({}) == []


def test_gemini_request_is_verbatim_unstored_and_the_upload_is_deleted(monkeypatch):
    import requests
    from smcp_analysis import audio_transcription as a
    calls, answers = [], {}

    class R:
        ok, status_code = True, 200

        def __init__(self, body, headers=None):
            self.body, self.headers = body, headers or {}

        def json(self):
            return self.body

    def post(url, **kw):
        calls.append(("POST", url, kw))
        if "/upload/" in url:
            return R({}, {"x-goog-upload-url": "https://up"})
        if url == "https://up":
            return R({"file": {"name": "files/a", "uri": "https://g/files/a", "state": "ACTIVE"}})
        return answers["last"]

    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "delete", lambda url, **kw: calls.append(("DELETE", url, kw)))
    answers["last"] = R(_gemini_body(("s", "Go ahead. Over.")))
    assert a.transcribe_gemini(b"x", "mp3", "k")["turns"][0]["utterance"] == "Go ahead. Over."
    sent = calls[2][2]["json"]
    assert sent["store"] is False and sent["model"] == "gemini-transcribe-1"
    config = sent["generation_config"]["transcription_config"]
    assert config["mode"]["type"] == "verbatim" and "custom_vocabulary" not in str(sent)
    assert calls[-1][0] == "DELETE"
    refused = R({"error": {"message": "API key not valid."}})
    refused.ok, refused.status_code = False, 401
    answers["last"] = refused
    try:
        a.transcribe_gemini(b"x", "mp3", "k")
        raise RuntimeError("should have failed")
    except a.AudioError as e:
        assert "401" in str(e) and "not valid" in str(e)
    assert calls[-1][0] == "DELETE"
