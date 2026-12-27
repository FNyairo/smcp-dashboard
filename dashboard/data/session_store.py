"""
session_store.py — session persistence for the full SMCP dashboard
====================================================================

Two-Increment Plan, Increment 1, step 8: backed by the same Supabase
Postgres (or local SQLite fallback) store as the MVP, instead of local
JSON files under data/sessions/. The public API — save_session /
load_session / load_history / delete_session / MAX_HISTORY — is
unchanged, so dashboard/app.py's call sites did not need to change.

Sessions here are the FULL derived session_data dict built by
_build_session_data() in dashboard/app.py (KPI_SUMMARY, DOMAIN_SCORES,
HEATMAP_DATA, SCORECARD, TRAINING_PLAN, ...) — stored whole as a
``payload`` column, addressed by the app's own "SES-Uxxxx" session_id
(``app_session_id``), alongside a few flat columns (compliance_rate,
total_utterances, violation_counts, operator_id) for lean querying.

Auth context (Increment 1, step 7) is read from
``st.session_state["auth_user"]`` when present, matching mvp/app.py's
pattern — Supabase RLS then scopes what each signed-in user can see or
write: cadets get their own sessions, instructors get everyone's.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from smcp_analysis.storage import (  # noqa: E402
    SessionStore, StorageError, pseudonymize_operator_id,
)

# How many recent sessions the sidebar history panel pulls from storage.
# (Under the old local-JSON store this was also a hard prune limit; on
# Supabase nothing is deleted, this just bounds what's fetched/shown.)
MAX_HISTORY = 20


@st.cache_resource
def _get_store() -> SessionStore:
    url = key = None
    try:
        url = st.secrets.get("SUPABASE_URL")
        key = st.secrets.get("SUPABASE_KEY")
    except Exception:  # no secrets file — env vars / sqlite fallback still apply
        pass
    store = SessionStore(supabase_url=url, supabase_key=key)
    # 2026-12-27: with Supabase configured, its absence is an outage, not offline
    # mode. Falling back to SQLite here used to open the dashboard with no login.
    # An exception is not cached, so the next visit tries again.
    if store.supabase_url and store.supabase_key and store.backend != "supabase":
        print(f"[session_store] {store.notes}", file=sys.stderr)
        raise StorageError("Supabase is configured but cannot be reached.")
    return store


def backend() -> str:
    """"supabase" | "sqlite" — lets app.py decide whether to enforce real
    auth (only meaningful once Supabase, with its RLS, is configured)."""
    return _get_store().backend


def _auth_context() -> tuple[str | None, str | None]:
    """(access_token, user_id) for the signed-in user, or (None, None) if
    running without auth (local SQLite / no Supabase configured)."""
    user = st.session_state.get("auth_user")
    if not user:
        return None, None
    return user.access_token, user.id


def _summary(session_data: dict) -> dict:
    """Lightweight summary record for the sidebar history list — same shape
    the old local-JSON version produced, so app.py's existing rendering
    code (rec["session_id"], rec["filename"], etc.) needs no changes."""
    kpi = session_data.get("KPI_SUMMARY", {})
    return {
        "session_id":       session_data.get("session_id", ""),
        "filename":         session_data.get("filename", "—"),
        "analyzed_at":      session_data.get("analyzed_at", "—"),
        "compliance_rate":  kpi.get("compliance_rate", 0.0),
        "critical":         kpi.get("critical_violations", 0),
        "high":             kpi.get("high_violations", 0),
        "advisory":         kpi.get("advisory_violations", 0),
        "total_utterances": kpi.get("total_utterances", 0),
    }


# ── Public API (unchanged signatures) ───────────────────────────────────────

def save_session(session_data: dict) -> None:
    """Persist a full session dict built by _build_session_data()."""
    store = _get_store()
    access_token, user_id = _auth_context()
    kpi = session_data.get("KPI_SUMMARY", {})
    meta = session_data.get("SESSION_META", {})
    violation_counts = {
        v["variable_id"]: v["count"]
        for v in session_data.get("VIOLATION_FREQUENCY", [])
    }
    try:
        store.save_session(
            {
                "total_utterances": kpi.get("total_utterances", 0),
                "compliance_rate": kpi.get("compliance_rate", 0.0),
                "counts": violation_counts,
                "violations": session_data.get("VIOLATIONS", []),
            },
            source="dashboard",
            operator_id=pseudonymize_operator_id(str(meta.get("operator", ""))),
            access_token=access_token,
            user_id=user_id,
            payload=session_data,
            app_session_id=session_data.get("session_id", ""),
        )
    except StorageError as exc:
        st.error(f"Session analysed but NOT saved: {exc}")


def load_operator_sessions(operator: str, limit: int = 100) -> list[dict]:
    """Every stored session of one operator, oldest first, for the trend view."""
    access_token, _ = _auth_context()
    try:
        rows = _get_store().list_sessions(limit=limit, access_token=access_token,
                                          include_payload=True)
    except StorageError:
        return []
    # Rows arrive newest first; reversed so that sessions saved in the same
    # minute (a batch upload) still come out in the order they were made.
    mine = [r["payload"] for r in reversed(rows) if r.get("payload")
            and r["payload"].get("SESSION_META", {}).get("operator") == operator]
    return sorted(mine, key=lambda p: (str(p["SESSION_META"].get("date", "")),
                                       p.get("analyzed_at", "")))


def load_session(session_id: str) -> dict | None:
    """Full session_data dict, or None if missing / not visible to this user."""
    store = _get_store()
    access_token, _ = _auth_context()
    try:
        row = store.get_session_by_app_id(session_id, access_token=access_token)
    except StorageError:
        return None
    return row.get("payload") if row else None


def load_history() -> list:
    """Session summaries, newest first (RLS-scoped to the signed-in user)."""
    store = _get_store()
    access_token, _ = _auth_context()
    try:
        rows = store.list_sessions(limit=MAX_HISTORY, access_token=access_token,
                                    include_payload=True)
    except StorageError:
        return []
    out = []
    for row in rows:
        payload = row.get("payload")
        if payload:
            out.append(_summary(payload))
    return out


def delete_session(session_id: str) -> bool:
    """Remove a session by its app_session_id. Returns True on a call that
    completed without error (Supabase DELETE doesn't report whether a row
    actually matched, unlike the old local-file version's existence check)."""
    store = _get_store()
    access_token, _ = _auth_context()
    try:
        store.delete_session_by_app_id(session_id, access_token=access_token)
        return True
    except StorageError:
        return False
