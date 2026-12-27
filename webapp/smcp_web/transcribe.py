"""Recording -> speaker-separated turns. Three engines, one output shape.

  whisper   Whisper large-v3 on this computer, through the project's own worker.
  gemini    Google Gemini Transcribe 1. The recording leaves the computer.
  mistral   Voxtral Small Transcribe 3 on Mistral's EU address. It leaves too.

All of them end in audio_worker.build_turns, the function the local worker uses,
so a turn means the same thing whichever engine heard it.

Two choices protect the assessment, and both follow the project's local worker:
  * verbatim output. Nothing that tidies speech is switched on.
  * no vocabulary hints. Feeding an engine SMCP words pushes doubtful sounds
    towards correct SMCP and makes trainees look better than they were.
"""

from __future__ import annotations

import time
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import httpx

GEMINI = "https://generativelanguage.googleapis.com"
GEMINI_MODEL = "gemini-transcribe-1"
GEMINI_MAX_S = 15 * 60          # Google's limit when speakers are separated
MISTRAL_MODEL = "voxtral-small-transcribe-3"
MIME = {"wav": "audio/wav", "mp3": "audio/mp3", "m4a": "audio/m4a", "flac": "audio/flac", "ogg": "audio/ogg"}
LOCALE = {"en": "en-US", "fi": "fi-FI", "sv": "sv-SE", "et": "et-EE"}

Progress = Callable[[str, float], None]


class TranscriptionError(RuntimeError):
    """A failure with a message fit to show on the page."""


@dataclass(frozen=True)
class EngineInfo:
    id: str
    name: str
    cloud: bool
    ready: bool
    note: str


def engines(cfg) -> list[EngineInfo]:
    from smcp_analysis.audio_transcription import worker_python
    local = worker_python() is not None
    found = [
        EngineInfo("gemini", "Gemini Transcribe 1", True, bool(cfg.gemini_key),
                   "Sends the recording to Google, which may process it outside the EU. Up to 15 minutes."
                   if cfg.gemini_key else "Needs a Gemini key: see README.md."),
        EngineInfo("mistral", "Voxtral Small 3 (Mistral)", True, bool(cfg.mistral_key),
                   "Sends the recording to Mistral's EU address."
                   if cfg.mistral_key else "Needs a Mistral key: see README.md."),
        EngineInfo("whisper", "Whisper large-v3", False, local,
                   "Runs on this computer; nothing is sent anywhere. Allow about two minutes per minute of audio."
                   if local else "Not installed here."),
    ]
    # On a server, show only what can be used there.
    return [e for e in found if e.ready or e.id == "gemini"] if cfg.public_url else found


def check_gemini(cfg, http: httpx.Client | None = None) -> str:
    """Ask Google whether the key works. Sends no audio and costs nothing."""
    if not cfg.gemini_key:
        return "no key yet"
    client = http or httpx.Client(timeout=8)
    try:
        r = client.get(f"{GEMINI}/v1beta/models/{GEMINI_MODEL}", headers={"x-goog-api-key": cfg.gemini_key})
        _checked(r, "Google")
        return "ready"
    except httpx.HTTPError as exc:
        return f"could not reach Google ({type(exc).__name__})"
    except TranscriptionError as exc:
        return str(exc)
    finally:
        if http is None:
            client.close()


def transcribe(cfg, engine: str, path: Path, *, speakers=0, language="en",
               progress: Progress = lambda s, p: None, http: httpx.Client | None = None) -> dict:
    if engine == "whisper":
        return _whisper(path, speakers, language, progress)
    client = http or httpx.Client(timeout=httpx.Timeout(600, connect=20))
    try:
        run = {"gemini": _gemini, "mistral": _mistral}[engine]
        return run(cfg, client, path, language, progress)
    except httpx.TransportError as exc:
        raise TranscriptionError(f"Could not reach the {engine.title()} service ({type(exc).__name__}).") from exc
    finally:
        if http is None:
            client.close()


def _whisper(path, speakers, language, progress) -> dict:
    from smcp_analysis.audio_transcription import AudioError, transcribe_whisper
    try:
        return transcribe_whisper(path.read_bytes(), path.suffix.lstrip("."), speakers=speakers,
                                  language=language, on_progress=progress)
    except AudioError as exc:
        raise TranscriptionError(str(exc)) from exc


def _checked(r: httpx.Response, service: str) -> httpx.Response:
    if r.is_success:
        return r
    try:
        body = r.json()
        error = body.get("error") if isinstance(body.get("error"), dict) else body
        detail = str(error.get("message") or error.get("detail") or "")[:300]
    except Exception:  # noqa: BLE001
        detail = ""
    hint = {401: "The API key was not accepted.", 403: "The API key is not allowed to do this.",
            429: "The usage limit has been reached."}.get(r.status_code, "")
    raise TranscriptionError(" ".join(x for x in (f"{service} refused the request ({r.status_code}).", hint, detail) if x))


def _seconds(value) -> float:
    return float(str(value or "0").rstrip("s") or 0)


def _turns(words: list[dict]) -> list[dict]:
    """words: {"word", "start", "end", "who"} -> the project's turns."""
    from smcp_analysis.audio_worker import build_turns
    ids: dict = {}
    spoken = [{"word": w["word"], "start": w["start"], "end": w["end"], "probability": 1.0} for w in words]
    diar = [{"start": w["start"], "end": w["end"], "speaker": ids.setdefault(w["who"], len(ids))} for w in words]
    turns = build_turns(spoken, diar)
    for t in turns:
        t["confidence"] = None       # these services do not say how sure they are
    return turns


def _result(name: str, words: list[dict], language: str) -> dict:
    if not words:
        raise TranscriptionError("No speech was found in this recording.")
    turns = _turns(words)
    return {"engine": name, "language": language, "duration": max(w["end"] for w in words), "turns": turns}


# ── Gemini ──────────────────────────────────────────────────────────────────
def gemini_request(uri: str, mime: str, language: str) -> dict:
    config: dict = {"mode": {"type": "verbatim", "diarization_mode": "speaker",
                             "timestamp_granularities": ["word"]}}
    if language in LOCALE:
        config["language_codes"] = [LOCALE[language]]
    return {"model": GEMINI_MODEL,
            "store": False,          # Google keeps requests by default
            "input": [{"type": "audio", "uri": uri, "mime_type": mime}],
            "generation_config": {"transcription_config": config}}


def gemini_words(body: dict) -> list[dict]:
    return [{"word": " " + a.get("text", "").strip(), "who": a.get("speaker", ""),
             "start": _seconds(a.get("start_offset")), "end": _seconds(a.get("end_offset"))}
            for step in body.get("steps") or [] for part in step.get("content") or []
            for a in part.get("annotations") or [] if a.get("type") == "word_info" and a.get("text", "").strip()]


def _wav_seconds(path: Path) -> float:
    try:
        with wave.open(str(path)) as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0.0


def _gemini(cfg, http, path, language, progress) -> dict:
    if path.suffix == ".wav" and _wav_seconds(path) > GEMINI_MAX_S:
        raise TranscriptionError("Gemini separates speakers only in recordings up to 15 minutes. "
                                 "Split this one, or choose another engine.")
    key = {"x-goog-api-key": cfg.gemini_key}
    size, mime = path.stat().st_size, MIME[path.suffix.lstrip(".")]
    progress("Sending to Google", 0.1)
    start = _checked(http.post(f"{GEMINI}/upload/v1beta/files", json={"file": {"display_name": "recording"}},
                               headers={**key, "X-Goog-Upload-Protocol": "resumable",
                                        "X-Goog-Upload-Command": "start",
                                        "X-Goog-Upload-Header-Content-Length": str(size),
                                        "X-Goog-Upload-Header-Content-Type": mime}), "Google")
    with path.open("rb") as fh:              # streamed, so a large file does not fill the memory
        file = _checked(http.post(start.headers["x-goog-upload-url"], content=iter(lambda: fh.read(1 << 20), b""),
                                  headers={"Content-Length": str(size), "X-Goog-Upload-Offset": "0",
                                           "X-Goog-Upload-Command": "upload, finalize"}), "Google").json()["file"]
    try:
        for _ in range(60):
            if file.get("state") != "PROCESSING":
                break
            time.sleep(2)
            file = _checked(http.get(f"{GEMINI}/v1beta/{file['name']}", headers=key), "Google").json()
        progress("Transcribing", 0.4)
        if file.get("state") == "FAILED":
            raise TranscriptionError("Google could not read this audio file.")
        body = _checked(http.post(f"{GEMINI}/v1beta/interactions", headers=key,
                                  json=gemini_request(file["uri"], mime, language)), "Google").json()
        if body.get("status", "completed") != "completed":
            raise TranscriptionError(f"Google did not finish the transcription (status: {body['status']}).")
    finally:
        # Do not leave the recording there for the usual 48 hours.
        try:
            http.delete(f"{GEMINI}/v1beta/{file['name']}", headers=key)
        except httpx.HTTPError:
            pass
    return _result(GEMINI_MODEL, gemini_words(body), language)


# ── Mistral ─────────────────────────────────────────────────────────────────
def mistral_words(body: dict) -> list[dict]:
    """Mistral times whole segments, so words are spread evenly inside each."""
    words = []
    for seg in body.get("segments") or []:
        parts = seg.get("text", "").split()
        step = (seg["end"] - seg["start"]) / len(parts) if parts else 0
        words += [{"word": " " + p, "who": seg.get("speaker_id") or "", "start": seg["start"] + i * step,
                   "end": seg["start"] + (i + 1) * step} for i, p in enumerate(parts)]
    return words


def _mistral(cfg, http, path, language, progress) -> dict:
    progress("Sending to Mistral", 0.2)
    with path.open("rb") as fh:
        body = _checked(http.post(
            f"{cfg.mistral_url}/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {cfg.mistral_key}"},
            data={"model": MISTRAL_MODEL, "diarize": "true", "timestamp_granularities": "segment"},
            files={"file": (f"recording{path.suffix}", fh, MIME[path.suffix.lstrip('.')])}), "Mistral").json()
    return _result(MISTRAL_MODEL, mistral_words(body), body.get("language") or language)
