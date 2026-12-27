"""
audio_transcription.py — the dashboard's side of the audio path (Node 0).

Recording -> turns -> (person confirms roles, corrects words) -> rows.

The rows returned by `turns_to_rows` have the same keys as an uploaded CSV
(speaker, timestamp, utterance), so the compliance engine cannot tell a
transcribed turn from a typed one. That boundary is deliberate: speech-to-text
error is a property of this layer and must stay measurable separately from the
rule engine's accuracy (HANDOVER.md, 2026-08-23).

Three engines, one output shape:
  * "gemini"     — Gemini Transcribe 1, a Google service. The recording LEAVES
                   this computer and may be processed outside the EU, so the page
                   asks for confirmation each time. Needs GEMINI_API_KEY.
                   It is given no SMCP vocabulary: hints would turn unclear
                   speech into correct SMCP and flatter the trainee.
  * "whisper"    — Whisper large-v3 + diarization on this computer.
  * "elevenlabs" — ElevenLabs Scribe, a cloud service. The recording LEAVES
                   this computer, so the page asks for confirmation each time.
                   Off unless ELEVENLABS_API_KEY is set.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
WORKER = Path(__file__).resolve().parent / "audio_worker.py"
ELEVENLABS_URL = "https://api.elevenlabs.io/v1/speech-to-text"
ELEVENLABS_MODEL = "scribe_v2"
GEMINI_URL = "https://generativelanguage.googleapis.com"
GEMINI_MODEL = "gemini-transcribe-1"
GEMINI_MAX_S = 15 * 60                  # Google's limit when speakers are separated
GEMINI_MIME = {"wav": "audio/wav", "mp3": "audio/mp3", "m4a": "audio/m4a",
               "flac": "audio/flac", "ogg": "audio/ogg"}
GEMINI_LOCALE = {"en": "en-US", "fi": "fi-FI", "sv": "sv-SE", "et": "et-EE"}
ROLES = ["VTS", "VESSEL", "PILOT", "OTHER"]


class AudioError(RuntimeError):
    """A transcription failure with a message fit to show on the page."""


def worker_python() -> Optional[Path]:
    """Interpreter of the project's .venv, or None if audio is not set up."""
    for rel in (".venv/Scripts/python.exe", ".venv/bin/python"):
        p = ROOT / rel
        if p.exists():
            return p
    return None


# ── engines ─────────────────────────────────────────────────────────────────
def transcribe_whisper(audio: bytes, suffix: str, *, speakers: int = 0,
                       language: str = "en",
                       on_progress: Callable[[str, float], None] = lambda s, p: None,
                       ) -> Dict[str, Any]:
    python = worker_python()
    if python is None:
        raise AudioError("Local transcription is not installed on this computer. "
                         "See requirements-audio.txt for the two setup commands.")
    with tempfile.TemporaryDirectory(prefix="smcp_audio_") as tmp:
        src, out, err = (Path(tmp) / n for n in (f"in.{suffix}", "out.json", "err.txt"))
        src.write_bytes(audio)
        with open(err, "w", encoding="utf-8") as err_fh:
            proc = subprocess.Popen(
                [str(python), str(WORKER), str(src), str(out),
                 "--speakers", str(speakers), "--language", language],
                stdout=subprocess.PIPE, stderr=err_fh, text=True, encoding="utf-8",
                env={**os.environ, "PYTHONUTF8": "1", "HF_HUB_DISABLE_SYMLINKS_WARNING": "1"},
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                for line in proc.stdout:
                    try:
                        msg = json.loads(line)
                        on_progress(msg["stage"], msg.get("progress") or 0.0)
                    except (ValueError, KeyError, TypeError):
                        continue
                proc.wait()
            finally:
                # Streamlit abandons a run by raising inside on_progress; do not
                # leave a multi-GB process behind when that happens.
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        if proc.returncode != 0 or not out.exists():
            lines = err.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            raise AudioError(lines[-1] if lines else "Transcription stopped unexpectedly.")
        return json.loads(out.read_text(encoding="utf-8"))


def gemini_key() -> Optional[str]:
    """GEMINI_API_KEY from the environment, or from webapp/.env on this computer."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    env = ROOT / "webapp" / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                key = value.strip().strip("\"'")
    return key or None


def _google(r):
    if r.ok:
        return r
    try:
        detail = str(r.json()["error"]["message"])[:300]
    except (ValueError, KeyError, TypeError):
        detail = ""
    raise AudioError(f"Google refused the request ({r.status_code}). {detail}".strip())


def _wav_seconds(audio: bytes) -> float:
    import io
    import wave
    try:
        with wave.open(io.BytesIO(audio)) as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0.0


def transcribe_gemini(audio: bytes, suffix: str, api_key: str, *, language: str = "en",
                      on_progress: Optional[Callable[[str, float], None]] = None) -> Dict[str, Any]:
    import time
    import requests
    say = on_progress or (lambda stage, p: None)
    if suffix == "wav" and _wav_seconds(audio) > GEMINI_MAX_S:
        raise AudioError("Gemini separates speakers only in recordings up to 15 minutes. "
                         "Split this one, or choose Whisper.")
    key, mime = {"x-goog-api-key": api_key}, GEMINI_MIME[suffix]
    config: Dict[str, Any] = {"mode": {"type": "verbatim", "diarization_mode": "speaker",
                                       "timestamp_granularities": ["word"]}}
    if language in GEMINI_LOCALE:
        config["language_codes"] = [GEMINI_LOCALE[language]]
    try:
        say("Sending to Google", 0.1)
        start = _google(requests.post(
            f"{GEMINI_URL}/upload/v1beta/files", json={"file": {"display_name": "recording"}}, timeout=60,
            headers={**key, "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                     "X-Goog-Upload-Header-Content-Length": str(len(audio)),
                     "X-Goog-Upload-Header-Content-Type": mime}))
        file = _google(requests.post(
            start.headers["x-goog-upload-url"], data=audio, timeout=600,
            headers={"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"})).json()["file"]
        try:
            for _ in range(60):
                if file.get("state") != "PROCESSING":
                    break
                time.sleep(2)
                file = _google(requests.get(f"{GEMINI_URL}/v1beta/{file['name']}", headers=key, timeout=60)).json()
            if file.get("state") == "FAILED":
                raise AudioError("Google could not read this audio file.")
            say("Transcribing", 0.4)
            body = _google(requests.post(
                f"{GEMINI_URL}/v1beta/interactions", headers=key, timeout=600,
                json={"model": GEMINI_MODEL, "store": False,      # Google keeps requests by default
                      "input": [{"type": "audio", "uri": file["uri"], "mime_type": mime}],
                      "generation_config": {"transcription_config": config}})).json()
            if body.get("status", "completed") != "completed":
                raise AudioError(f"Google did not finish the transcription (status: {body['status']}).")
        finally:
            try:                                                  # else it stays there for 48 hours
                requests.delete(f"{GEMINI_URL}/v1beta/{file['name']}", headers=key, timeout=60)
            except requests.RequestException:
                pass
    except requests.RequestException as e:
        raise AudioError(f"Could not reach Google: {type(e).__name__}") from e
    turns = gemini_turns(body)
    return {"engine": GEMINI_MODEL, "language": language,
            "duration": turns[-1]["end"] if turns else 0.0, "turns": turns}


def gemini_turns(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Gemini's word list -> the same turns the local worker returns."""
    from smcp_analysis.audio_worker import build_turns
    seconds = lambda v: float(str(v or "0").rstrip("s") or 0)
    spoken, diar, ids = [], [], {}
    for step in body.get("steps") or []:
        for part in step.get("content") or []:
            for a in part.get("annotations") or []:
                text = str(a.get("text") or "").strip()
                if a.get("type") != "word_info" or not text:
                    continue
                t = {"start": seconds(a.get("start_offset")), "end": seconds(a.get("end_offset"))}
                spoken.append({"word": " " + text, "probability": 1.0, **t})
                diar.append({**t, "speaker": ids.setdefault(a.get("speaker", ""), len(ids))})
    turns = build_turns(spoken, diar)
    for t in turns:
        t["confidence"] = None            # Google does not say how sure it is
    return turns


def transcribe_elevenlabs(audio: bytes, filename: str, api_key: str, *,
                          speakers: int = 0, language: str = "en") -> Dict[str, Any]:
    import requests
    data = {"model_id": ELEVENLABS_MODEL, "diarize": "true",
            "timestamps_granularity": "word", "tag_audio_events": "false"}
    if language != "auto":
        data["language_code"] = language
    if speakers:
        data["num_speakers"] = str(speakers)
    try:
        r = requests.post(ELEVENLABS_URL, headers={"xi-api-key": api_key},
                          data=data, files={"file": (filename, audio)}, timeout=600)
    except requests.RequestException as e:
        raise AudioError(f"Could not reach ElevenLabs: {type(e).__name__}") from e
    if r.status_code != 200:
        raise AudioError(f"ElevenLabs refused the request ({r.status_code}): {r.text[:200]}")
    body = r.json()
    turns = elevenlabs_turns(body.get("words", []))
    return {"engine": f"elevenlabs-{ELEVENLABS_MODEL}",
            "language": body.get("language_code", ""),
            "duration": turns[-1]["end"] if turns else 0.0, "turns": turns}


def elevenlabs_turns(words: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Scribe's word list -> the same turns the local worker returns."""
    import math
    from smcp_analysis.audio_worker import build_turns
    spoken, ids, pending = [], {}, ""
    for w in words:
        if w.get("type") == "spacing":
            pending = " "
            continue
        if w.get("type") != "word":
            continue
        spk = ids.setdefault(w.get("speaker_id"), len(ids))
        spoken.append({"word": pending + w["text"], "start": w["start"], "end": w["end"],
                       "probability": math.exp(min(w.get("logprob") or 0.0, 0.0)),
                       "_spk": spk})
        pending = ""
    diar = [{"start": w["start"], "end": w["end"], "speaker": w["_spk"]} for w in spoken]
    return build_turns(spoken, diar)


# ── roles and rows ──────────────────────────────────────────────────────────
_VTS_WORD = re.compile(r"\b(?:VTS|traffic|radio|control|port|harbou?r|cent(?:re|er))\b", re.I)
_THIS_IS = re.compile(r"\bthis is\s+([^.,;:?!]{1,60})", re.I)


def suggest_vts(turns: List[Dict[str, Any]]) -> Optional[str]:
    """Which speaker calls itself a VTS? A suggestion for the person to confirm,
    from self-identification only ("this is Harbour VTS"); None when unclear."""
    score: Dict[str, int] = {}
    for t in turns:
        score.setdefault(t["speaker"], 0)
        for name in _THIS_IS.findall(t["utterance"]):
            score[t["speaker"]] += 1 if _VTS_WORD.search(name) else -1
    if not score:
        return None
    ranked = sorted(score.items(), key=lambda kv: -kv[1])
    if ranked[0][1] > 0 and (len(ranked) == 1 or ranked[1][1] < ranked[0][1]):
        return ranked[0][0]
    # Two speakers and one clearly names itself as something else.
    if len(ranked) == 2 and ranked[0][1] == 0 and ranked[1][1] < 0:
        return ranked[0][0]
    return None


def clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def turns_to_rows(turns: List[Dict[str, Any]], roles: Dict[str, str]) -> List[Dict[str, str]]:
    """Reviewed turns -> upload-shaped rows. `roles` maps SPEAKER n -> VTS etc."""
    return [{"speaker": roles.get(t["speaker"], t["speaker"]),
             "timestamp": clock(t["start"]),
             "utterance": str(t["utterance"]).strip()}
            for t in turns if str(t["utterance"] or "").strip()]
