"""
audio_worker.py — Node 0: recording -> speaker-separated turns, fully local.

Runs as a SEPARATE PROCESS under the project's .venv, never inside Streamlit:
Whisper large-v3 needs several GB of RAM and minutes of CPU, and the dashboard's
own environment should not have to carry its dependencies. The dashboard talks
to this file only through smcp_analysis/audio_transcription.py.

    .venv/Scripts/python smcp_analysis/audio_worker.py in.wav out.json

ASR          : OpenAI Whisper large-v3 (faster-whisper / CTranslate2, int8 on CPU)
Diarization  : pyannote segmentation-3.0 + WeSpeaker CAM++ embeddings, see
               diarization.py (no account, no token, nothing uploaded)

Two choices that matter for assessment validity:

* NO initial prompt. Priming Whisper with SMCP vocabulary pushes doubtful words
  towards textbook SMCP, i.e. it would make trainees look more compliant than
  they were. The transcript has to be what was said.
* Speakers come out as SPEAKER 1, SPEAKER 2 ... Which one is the VTS is decided
  by a person in the dashboard, not here.

Protocol: one JSON object per line on stdout ({"stage": ..., "progress": 0-1});
the result goes to the output file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

MODEL_DIR = Path.home() / ".cache" / "smcp-asr"
SPEAKER_MODELS = {
    "segmentation.onnx": (
        "https://huggingface.co/csukuangfj/sherpa-onnx-pyannote-segmentation-3-0/resolve/main/model.onnx",
        "220ad67ca923bef2fa91f2390c786097bf305bceb5e261d4af67b38e938e1079"),
    "speaker_campplus_lm.onnx": (
        "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/wespeaker_en_voxceleb_CAM++_LM.onnx",
        "0be5daa2973ccf935ff75016ac908e78a2b8bba6b0d92a4d51474a6f4e767704"),
}
SAMPLE_RATE = 16000
# A same-speaker silence longer than this is treated as a new transmission.
MAX_GAP_S = 2.0
# Pause after OVER / OUT that confirms it closed the transmission.
MIN_HANDOVER_S = 0.3
# A run of words shorter than this, sandwiched between two runs of one other
# speaker with no pause, is diarization jitter rather than a real turn.
MIN_ISLAND_S = 0.4


# ── pure functions (tested in test_audio_pipeline.py, no models needed) ─────
def assign_speakers(words, diar):
    """Give each word the diarized speaker it overlaps most, else the nearest."""
    out = []
    for w in words:
        best, best_overlap = None, 0.0
        for d in diar:
            overlap = min(w["end"], d["end"]) - max(w["start"], d["start"])
            if overlap > best_overlap:
                best, best_overlap = d["speaker"], overlap
        if best is None and diar:
            mid = (w["start"] + w["end"]) / 2
            best = min(diar, key=lambda d: max(d["start"] - mid, mid - d["end"], 0))["speaker"]
        out.append(dict(w, speaker=best if best is not None else 0))
    return out


def handovers(words):
    """End times of OVER / OUT followed by a pause: the key was released there.
    The pause matters ("over the bar", "out of channel" are ordinary words)."""
    out = []
    for i, w in enumerate(words):
        if w["word"].strip(" .,!?").lower() in ("over", "out") and (
                i + 1 == len(words) or words[i + 1]["start"] - w["end"] >= MIN_HANDOVER_S
                or w["word"].rstrip()[-1:] in ".!"):
            out.append(w["end"])
    return out


def _runs(words):
    ends = set(handovers(words))
    runs = []
    for w in words:
        if (runs and runs[-1][-1]["speaker"] == w["speaker"]
                and runs[-1][-1]["end"] not in ends
                and w["start"] - runs[-1][-1]["end"] <= MAX_GAP_S):
            runs[-1].append(w)
        else:
            runs.append([w])
    return runs


def build_turns(words, diar):
    """Words + diarization -> one row per transmission, speakers numbered in
    order of first appearance."""
    words = assign_speakers(words, diar)
    runs = _runs(words)
    for i in range(1, len(runs) - 1):
        before, here, after = runs[i - 1], runs[i], runs[i + 1]
        if (before[-1]["speaker"] == after[0]["speaker"] != here[0]["speaker"]
                and here[-1]["end"] - here[0]["start"] < MIN_ISLAND_S
                and here[0]["start"] - before[-1]["end"] < 0.25
                and after[0]["start"] - here[-1]["end"] < 0.25):
            for w in here:
                w["speaker"] = before[-1]["speaker"]
    order, turns = {}, []
    for run in _runs(words):
        n = order.setdefault(run[0]["speaker"], len(order) + 1)
        start, end = run[0]["start"], run[-1]["end"]
        dur = max(end - start, 0.001)
        turns.append({
            "speaker": f"SPEAKER {n}",
            "start": round(start, 2),
            "end": round(end, 2),
            "utterance": "".join(w["word"] for w in run).strip(),
            "confidence": round(sum(w["probability"] for w in run) / len(run), 3),
            "words_per_minute": round(len(run) / dur * 60),
        })
    return join_lone_endings([t for t in turns if t["utterance"]])


def join_lone_endings(turns):
    """A turn that is only "Over." or "Out." is the end of the transmission
    before it: nobody keys the radio to say just that."""
    ending = lambda text: re.sub(r"[^a-z]", "", text.lower().split()[-1]) in ("over", "out")
    joined = []
    for t in turns:
        if joined and len(t["utterance"].split()) == 1 and ending(t["utterance"]) \
                and not ending(joined[-1]["utterance"]):
            last = joined[-1]
            n = len(last["utterance"].split())
            last["confidence"] = round((last["confidence"] * n + t["confidence"]) / (n + 1), 3)
            last["utterance"] += " " + t["utterance"]
            last["end"] = t["end"]
            last["words_per_minute"] = round((n + 1) / max(t["end"] - last["start"], 0.001) * 60)
        else:
            joined.append(t)
    return joined


# ── model stages ────────────────────────────────────────────────────────────
def emit(stage, progress=None):
    print(json.dumps({"stage": stage, "progress": progress}), flush=True)


def transcribe(samples, model_name, language):
    from faster_whisper import WhisperModel
    emit("Loading Whisper", 0.0)
    try:
        # Already downloaded: never touch the network.
        model = WhisperModel(model_name, device="cpu", compute_type="int8",
                             local_files_only=True)
    except Exception:
        emit("Downloading Whisper (first run only, about 3 GB)", 0.0)
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        samples, language=language, beam_size=5, word_timestamps=True,
        vad_filter=True, condition_on_previous_text=False)
    total = len(samples) / SAMPLE_RATE
    words = []
    for s in segments:
        words += [{"word": w.word, "start": float(w.start), "end": float(w.end),
                   "probability": float(w.probability)} for w in (s.words or [])]
        emit("Transcribing", min(s.end / total, 1.0))
    return words, info.language


def speaker_model(name):
    """Path to a speaker model, fetched once and checked against its hash."""
    path = MODEL_DIR / name
    if not path.exists():
        url, sha = SPEAKER_MODELS[name]
        emit("Downloading speaker model (first run only)", 0.0)
        data = urllib.request.urlopen(url, timeout=60).read()
        if hashlib.sha256(data).hexdigest() != sha:
            raise RuntimeError(f"{name}: downloaded file does not match the expected hash")
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path


def diarize(samples, num_speakers, words=()):
    from diarization import diarize as run       # sibling file, script directory
    return run(samples, speaker_model("segmentation.onnx"),
               speaker_model("speaker_campplus_lm.onnx"), num_speakers,
               handovers=handovers(words))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("audio")
    p.add_argument("output")
    p.add_argument("--model", default="large-v3")
    p.add_argument("--language", default="en")
    p.add_argument("--speakers", type=int, default=0, help="0 = detect")
    a = p.parse_args()

    from faster_whisper import decode_audio
    t0 = time.perf_counter()
    samples = decode_audio(a.audio, sampling_rate=SAMPLE_RATE)
    words, language = transcribe(
        samples, a.model, None if a.language == "auto" else a.language)
    t1 = time.perf_counter()
    emit("Separating speakers", 1.0)
    diar = diarize(samples, a.speakers, words)
    result = {
        "engine": f"whisper-{a.model}",
        "language": language,
        "duration": round(len(samples) / SAMPLE_RATE, 2),
        "asr_seconds": round(t1 - t0, 1),
        "diarization_seconds": round(time.perf_counter() - t1, 1),
        "turns": build_turns(words, diar),
    }
    Path(a.output).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    emit("Done", 1.0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
