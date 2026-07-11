"""
text_parsing.py — shared plain-text speaker-label parsing
===========================================================

2026-07: moved here from dashboard/app.py so mvp/app.py can use the same
parser instead of duplicating the regex (HANDOVER.md, "borrow from main"
enhancement #2 — the _split_speaker_label() parser). dashboard/app.py now
imports split_speaker_label from this module instead of defining its own
copy; nothing about its behaviour changed in that move.

This is plain TEXT parsing, not audio speaker recognition. It reads a
label a human already typed at the start of a transcript line (the
convention used throughout this project's practice scenarios and CSV/XLSX/
DOCX uploads) and splits it into (speaker, utterance). True speaker
diarisation from audio is a separate, unrelated capability tracked in
SMCP_Dashboard_TwoIncrement_Plan.md under the Increment 2 input-router work.
"""

import re

# Matches a leading "SPEAKER:" / "SPEAKER -" / "SPEAKER –" label at the start
# of a line, e.g. "VESSEL: entering your area, over." or "STATION VTS - good
# morning." Captures the label and the remaining utterance text separately.
SPEAKER_LABEL_RE = re.compile(
    r"^\s*([A-Za-z][A-Za-z0-9 .]{0,22}?)\s*[:\-–—]\s+(.+)$"
)


def split_speaker_label(text: str) -> tuple[str, str]:
    """Text-format speaker parsing (NOT audio speaker recognition).

    If ``text`` already starts with an explicit "VESSEL:" / "STATION VTS -"
    style label — the convention used throughout this project's practice
    scenarios — split it into (speaker, utterance). Otherwise return
    ("", text) unchanged so callers fall back to whatever speaker value
    (if any) they already have.

    This only reads a label that a human already wrote at the start of the
    line; it does not infer who is speaking from tone, voice, or content.
    True speaker recognition — identifying who is talking from the audio
    itself — is a separate, audio-side capability tracked in
    SMCP_Dashboard_TwoIncrement_Plan.md under the Increment 2 input-router
    work.
    """
    if not text:
        return "", text
    m = SPEAKER_LABEL_RE.match(text)
    if not m:
        return "", text
    label, rest = m.group(1).strip(), m.group(2).strip()
    # Guard against false positives, e.g. a timestamp-like prefix or a
    # full clause that happens to contain a colon — only treat this as a
    # speaker label if it's short, like a callsign or role word.
    if not rest or len(label.split()) > 3 or len(label) > 22:
        return "", text
    return label.upper(), rest
