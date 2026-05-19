"""
session_store.py — Disk-based session persistence for the SMCP dashboard.

Sessions are saved as individual JSON files under data/sessions/.
A lightweight history index (history.json) stores the last MAX_HISTORY
session summaries so the sidebar can display them without loading full data.

Usage
-----
    from data.session_store import save_session, load_session, load_history

    # After analysis:
    save_session(session_data)          # writes session_data to disk

    # Sidebar / on login:
    history = load_history()            # list of summary dicts, newest first

    # When user clicks a history item:
    data = load_session(session_id)     # full session dict, or None if missing
"""

import json
import os
from pathlib import Path

# ── Storage paths ─────────────────────────────────────────────────────────────
_HERE         = Path(__file__).parent
SESSIONS_DIR  = _HERE / "sessions"
HISTORY_FILE  = SESSIONS_DIR / "history.json"
MAX_HISTORY   = 5          # maximum sessions kept on disk


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ensure_dir() -> None:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


def _summary(session_data: dict) -> dict:
    """Extract the lightweight summary record stored in history.json."""
    kpi = session_data.get("KPI_SUMMARY", {})
    return {
        "session_id":      session_data["session_id"],
        "filename":        session_data.get("filename", "—"),
        "analyzed_at":     session_data.get("analyzed_at", "—"),
        "compliance_rate": kpi.get("compliance_rate", 0.0),
        "critical":        kpi.get("critical_violations", 0),
        "high":            kpi.get("high_violations", 0),
        "advisory":        kpi.get("advisory_violations", 0),
        "total_utterances": kpi.get("total_utterances", 0),
    }


# ── Public API ────────────────────────────────────────────────────────────────

def save_session(session_data: dict) -> None:
    """
    Persist a full session dict to disk.

    - Writes  data/sessions/{session_id}.json
    - Updates data/sessions/history.json (keeps last MAX_HISTORY entries)
    """
    _ensure_dir()
    sid  = session_data["session_id"]
    path = SESSIONS_DIR / f"{sid}.json"

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(session_data, fh, ensure_ascii=False, indent=2, default=str)

    # ── Update history index ──────────────────────────────────────────────────
    history = load_history()

    # Remove any existing entry for the same session_id (de-duplicate)
    history = [h for h in history if h["session_id"] != sid]

    # Prepend newest entry
    history.insert(0, _summary(session_data))

    # Trim to limit and prune orphaned JSON files
    keep_ids = {h["session_id"] for h in history[:MAX_HISTORY]}
    history  = history[:MAX_HISTORY]

    # Delete JSON files for sessions that fell off the list
    for p in SESSIONS_DIR.glob("SES-*.json"):
        if p.stem not in keep_ids:
            try:
                p.unlink()
            except OSError:
                pass

    with open(HISTORY_FILE, "w", encoding="utf-8") as fh:
        json.dump(history, fh, ensure_ascii=False, indent=2)


def load_session(session_id: str) -> dict | None:
    """
    Load a full session dict from disk.
    Returns None if the file does not exist or cannot be parsed.
    """
    path = SESSIONS_DIR / f"{session_id}.json"
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def load_history() -> list:
    """
    Return the list of session summary records (newest first).
    Returns an empty list if no history file exists yet.
    """
    if not HISTORY_FILE.exists():
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def delete_session(session_id: str) -> bool:
    """
    Remove a session from disk and from the history index.
    Returns True if the session file was found and deleted.
    """
    path = SESSIONS_DIR / f"{session_id}.json"
    deleted = False
    if path.exists():
        try:
            path.unlink()
            deleted = True
        except OSError:
            pass

    history = [h for h in load_history() if h["session_id"] != session_id]
    _ensure_dir()
    with open(HISTORY_FILE, "w", encoding="utf-8") as fh:
        json.dump(history, fh, ensure_ascii=False, indent=2)

    return deleted
