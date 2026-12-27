"""
audio_panel.py — recording -> reviewed transcript, on the Upload page.

Three steps, and scoring stays closed until the third is done:
  1. transcribe (Gemini Transcribe 1, Whisper large-v3 on this computer, or ElevenLabs)
  2. say who is who — the software separates voices, a person names the roles
  3. correct the text against the recording and confirm it

Returns the same dict _parse_uploaded_transcript() does, so everything after
this panel treats a recording exactly like an uploaded transcript.
"""

from __future__ import annotations

import hashlib
import os

import pandas as pd
import streamlit as st

from smcp_analysis import audio_transcription as audio

LANGUAGES = {"English": "en", "Detect automatically": "auto", "Finnish": "fi",
             "Estonian": "et", "Swedish": "sv"}


GEMINI = "Gemini Transcribe 1 (Google)"
WHISPER = "Whisper large-v3 (this computer)"
ELEVENLABS = "ElevenLabs Scribe (cloud)"


def _secret(name: str) -> str | None:
    try:
        key = st.secrets.get(name)
    except Exception:                       # no secrets file
        key = None
    return key or os.environ.get(name)


def _transcribe(data: bytes, fname: str, ext: str):
    """Engine choice and the Transcribe button. Stores the result; returns it."""
    # On a server the key costs its owner money, so only signed-in people get it.
    signed_in = bool(st.session_state.get("auth_user"))
    keys = {GEMINI: audio.gemini_key() or (_secret("GEMINI_API_KEY") if signed_in else None),
            ELEVENLABS: _secret("ELEVENLABS_API_KEY")}
    engines = [e for e in (GEMINI, WHISPER, ELEVENLABS) if e == WHISPER or keys[e]]
    c1, c2, c3 = st.columns([2, 1, 1])
    engine = c1.selectbox("Speech engine", engines, key="audio_engine")
    speakers = c2.selectbox("Speakers", [2, 3, 4, 0], key="audio_speakers",
                            format_func=lambda n: "Detect" if n == 0 else str(n),
                            disabled=engine == GEMINI,
                            help="Set the number when you know it. Detection is less "
                                 "reliable on noisy radio audio. Gemini always detects it.")
    language = LANGUAGES[c3.selectbox("Spoken language", list(LANGUAGES), key="audio_language")]
    cloud = engine != WHISPER
    company = "Google" if engine == GEMINI else "ElevenLabs"

    cache = st.session_state.setdefault("audio_results", {})
    cid = hashlib.sha256(data).hexdigest()[:16] + f"|{engine}|{speakers}|{language}"
    if cid in cache:
        return cid, cache[cid]

    allowed = True
    if cloud:
        st.warning(f"This sends the recording to {company}, outside this computer"
                   + (", possibly outside the EU. Up to 15 minutes. " if engine == GEMINI else ". ")
                   + "Use it only for recordings you are cleared to share.")
        allowed = st.checkbox(f"I am cleared to send this recording to {company}",
                              key=f"audio_cloud_ok_{cid}")
    elif audio.worker_python() is None:
        st.error("Local transcription is not installed here. The setup commands are "
                 "in requirements-audio.txt.")
        allowed = False
    else:
        st.caption("Runs on this computer; nothing is uploaded. Without a graphics "
                   "card, allow about two minutes per minute of audio.")

    if not st.button("🎙️  Transcribe recording", key="audio_run", disabled=not allowed):
        return cid, None

    bar = st.progress(0.0, text="Starting…")
    try:
        if engine == GEMINI:
            result = audio.transcribe_gemini(
                data, ext, keys[GEMINI], language=language,
                on_progress=lambda s, p: bar.progress(p, text=f"{s}…"))
        elif engine == ELEVENLABS:
            bar.progress(0.1, text="Waiting for ElevenLabs…")
            result = audio.transcribe_elevenlabs(data, fname, keys[ELEVENLABS], speakers=speakers,
                                                 language=language)
        else:
            result = audio.transcribe_whisper(
                data, ext, speakers=speakers, language=language,
                on_progress=lambda s, p: bar.progress(min(max(p, 0.0), 1.0), text=f"{s}…"))
    except audio.AudioError as e:
        bar.empty()
        st.error(f"Transcription failed: {e}")
        return cid, None
    bar.empty()
    cache[cid] = result
    return cid, result


def render_audio_panel(uploaded) -> dict | None:
    """The panel for one recording. None until the transcript is confirmed."""
    fname = uploaded.name
    ext = fname.rsplit(".", 1)[-1].lower()
    data = uploaded.getvalue()
    st.audio(data, format=f"audio/{'mpeg' if ext == 'mp3' else ext}")

    cid, result = _transcribe(data, fname, ext)
    if result is None:
        return None
    turns = result["turns"]
    if not turns:
        st.warning("No speech was found in this recording.")
        return None

    st.markdown("**Who is speaking?**")
    st.caption("Voices are separated by software and can be mixed up, most often on noisy "
               "recordings. Fix any line given to the wrong speaker in the table below.")
    labels = list(dict.fromkeys(t["speaker"] for t in turns))
    vts = audio.suggest_vts(turns)
    roles = {}
    for col, label in zip(st.columns(len(labels)), labels):
        guess = "VTS" if label == vts else "VESSEL" if vts else None
        roles[label] = col.selectbox(
            label.title(), audio.ROLES, key=f"audio_role_{cid}_{label}",
            index=audio.ROLES.index(guess) if guess else None,
            placeholder="Choose a role")
        first = next(t["utterance"] for t in turns if t["speaker"] == label)
        col.caption(f"“{first[:90]}{'…' if len(first) > 90 else ''}”")
    if None in roles.values():
        st.info("Choose a role for every speaker to continue.")
        return None

    st.markdown("**Check the transcript against the recording**")
    sure = all(t["confidence"] is not None for t in turns)       # Gemini gives none
    st.caption("Click a cell to correct it. "
               + ("Low confidence marks words the engine was unsure of. " if sure else
                  "This engine does not say how sure it is, so listen to every line. ")
               + "Correct what was misheard, not what was said wrongly.")
    base = pd.DataFrame([{**row, "confidence": t["confidence"] * 100 if sure else None}
                         for row, t in zip(audio.turns_to_rows(turns, roles), turns)])
    edited = st.data_editor(
        base, hide_index=True, use_container_width=True, num_rows="dynamic",
        key=f"audio_edit_{cid}_{'-'.join(roles.values())}",
        column_order=["timestamp", "speaker", "utterance"] + ["confidence"] * sure,
        column_config={
            "timestamp": st.column_config.TextColumn("Time", width="small"),
            "speaker": st.column_config.SelectboxColumn("Speaker", options=audio.ROLES,
                                                        required=True, width="small"),
            "utterance": st.column_config.TextColumn("What was said", width="large"),
            "confidence": st.column_config.NumberColumn("Confidence", format="%.0f%%",
                                                        disabled=True, width="small"),
        })
    if not st.checkbox("I have checked this transcript against the recording",
                       key=f"audio_ok_{cid}"):
        st.info("Confirm the transcript to go on to scoring.")
        return None

    keep = ["speaker", "timestamp", "utterance"]
    rows = [r for r in edited[keep].fillna("").astype(str).to_dict("records")
            if r["utterance"].strip()]
    original = base[keep].astype(str).to_dict("records")
    return {
        "fname": fname, "ext": ext, "rows": rows, "sheets": {"Recording": rows},
        "session_meta_raw": {}, "parse_error": None,
        "source": "audio",
        "asr": {"engine": result["engine"], "duration": result["duration"],
                "turns": len(original),
                "turns_changed_in_review": sum(r not in original for r in rows)
                                           + max(len(original) - len(rows), 0),
                "machine_transcript": turns},
    }
