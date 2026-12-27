"""
storage.py — session persistence for the SMCP dashboard
========================================================

Two-Increment Plan, Increment 1, step 6: sessions stop being wiped.

Backend selection
-----------------
1. **Supabase Postgres** (EU region) — used when a Supabase URL and key
   are available, either passed explicitly or via the environment
   variables ``SUPABASE_URL`` and ``SUPABASE_KEY``. Talks plain PostgREST
   over HTTPS with ``requests`` — no supabase-py dependency.
2. **Local SQLite fallback** — used when Supabase is not configured or
   not reachable at startup, so the MVP is testable offline today.
   Same record shape, so switching to Supabase later loses nothing
   (see ``migrate_sqlite_to_supabase``).

This module has NO Streamlit dependency — it is part of the standalone,
unit-testable analysis layer. The Streamlit apps read credentials from
``st.secrets`` / env and pass them in.

Setup (one-time, ~5 min)
------------------------
1. Create a free Supabase project at https://supabase.com — choose an
   **EU region** (e.g. eu-central-1, Frankfurt) for the GDPR framing.
2. In the SQL Editor, run ``supabase_schema.sql`` from the project root.
3. Project Settings → API: copy the Project URL and the ``anon`` key into
   ``.streamlit/secrets.toml`` (see secrets.toml.example) or export them:

       export SUPABASE_URL="https://xxxx.supabase.co"
       export SUPABASE_KEY="eyJ..."

Until then, everything lands in ``smcp_sessions.db`` next to this file's
project root and the app reports which backend it is using.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

try:
    import requests
except ImportError:  # requests ships with streamlit; belt-and-braces
    requests = None

TABLE = "smcp_sessions"
_DEFAULT_SQLITE = Path(__file__).resolve().parent.parent / "smcp_sessions.db"

# Summary columns returned by list_sessions (transcript/violations excluded).
_SUMMARY_COLS = ("id,created_at,source,operator_id,total_utterances,"
                 "compliance_rate,violation_counts,engine_version,user_id")


class StorageError(RuntimeError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _maybe_json(value, default):
    """Normalise a JSON column that may arrive already-parsed.

    SQLite stores these as TEXT (so they come back as strings and need
    decoding); Supabase stores them as jsonb and PostgREST decodes them for us.
    Any read path shared by both backends must tolerate either shape — calling
    json.loads() on a dict raises TypeError. Returns ``default`` for NULL/empty.
    """
    if value is None or value == "":
        return default
    if isinstance(value, (str, bytes, bytearray)):
        return json.loads(value)
    return value


def pseudonymize_operator_id(raw_id: str, *, salt: str = "") -> str:
    """One-way pseudonymize an operator-entered identifier before it is
    ever written to storage (Increment 1, step 7 — GDPR anonymization).

    Deterministic: the same raw id always hashes to the same value, so an
    instructor who keeps a private raw-id -> cadet mapping can still track
    one cadet's sessions over time, but the stored value itself reveals
    nothing. ``salt`` can be set via the SMCP_HASH_SALT env var to make the
    hash specific to your deployment (recommended for production).

    Returns "" unchanged for an empty input — there's nothing to protect.
    """
    if not raw_id:
        return ""
    salt = salt or os.environ.get("SMCP_HASH_SALT", "")
    digest = hashlib.sha256((salt + raw_id).encode("utf-8")).hexdigest()[:12]
    return f"op_{digest}"


class SessionStore:
    """Persist analysed sessions to Supabase, or SQLite as a fallback.

    Public attributes
    -----------------
    backend : "supabase" | "sqlite"
    notes   : human-readable string explaining the backend choice
              (surface this in the UI so the user always knows where
              their data went).
    """

    def __init__(self, supabase_url: str | None = None,
                 supabase_key: str | None = None,
                 sqlite_path: str | Path | None = None):
        self.supabase_url = (supabase_url or os.environ.get("SUPABASE_URL", "")).rstrip("/")
        self.supabase_key = supabase_key or os.environ.get("SUPABASE_KEY", "")
        self.sqlite_path = Path(sqlite_path) if sqlite_path else _DEFAULT_SQLITE

        if self.supabase_url and self.supabase_key and requests is not None:
            ok, msg = self._probe_supabase()
            if ok:
                self.backend = "supabase"
                self.notes = f"Connected to Supabase ({self.supabase_url})."
                return
            self.backend = "sqlite"
            self.notes = (f"Supabase configured but unreachable ({msg}); "
                          f"falling back to local SQLite at {self.sqlite_path}.")
        else:
            self.backend = "sqlite"
            reason = ("requests not installed" if requests is None and self.supabase_url
                      else "SUPABASE_URL / SUPABASE_KEY not set")
            self.notes = (f"Supabase not configured ({reason}); using local "
                          f"SQLite at {self.sqlite_path}. Data persists on this "
                          f"machine but not across Streamlit Cloud redeploys.")
        self._init_sqlite()

    # ── Supabase (PostgREST) ─────────────────────────────────────────────

    def _sb_headers(self, prefer: str | None = None,
                    access_token: str | None = None) -> dict:
        """Headers for a PostgREST call. ``apikey`` is always the anon key;
        ``Authorization`` is the signed-in user's JWT when provided (so RLS
        policies evaluate as that user), falling back to the anon key for
        the unauthenticated startup probe only.
        """
        h = {
            "apikey": self.supabase_key,
            "Authorization": f"Bearer {access_token or self.supabase_key}",
            "Content-Type": "application/json",
        }
        if prefer:
            h["Prefer"] = prefer
        return h

    def _sb_endpoint(self) -> str:
        return f"{self.supabase_url}/rest/v1/{TABLE}"

    def _probe_supabase(self) -> tuple[bool, str]:
        try:
            r = requests.get(f"{self._sb_endpoint()}?select=id&limit=1",
                             headers=self._sb_headers(), timeout=6)
            if r.status_code in (200, 206):
                return True, "ok"
            if r.status_code == 404:
                return False, (f"table '{TABLE}' not found — run "
                               "supabase_schema.sql in the Supabase SQL Editor")
            return False, f"HTTP {r.status_code}: {r.text[:200]}"
        except Exception as exc:  # noqa: BLE001
            return False, str(exc)

    # ── SQLite fallback ──────────────────────────────────────────────────

    def _init_sqlite(self):
        with sqlite3.connect(self.sqlite_path) as con:
            con.execute(f"""
                CREATE TABLE IF NOT EXISTS {TABLE} (
                    id               TEXT PRIMARY KEY,
                    created_at       TEXT NOT NULL,
                    source           TEXT,
                    operator_id      TEXT,
                    transcript       TEXT,
                    total_utterances INTEGER,
                    compliance_rate  REAL,
                    violation_counts TEXT,
                    violations       TEXT,
                    engine_version   TEXT,
                    user_id          TEXT,
                    payload          TEXT,
                    app_session_id   TEXT
                )
            """)
            # Migrate-safe: a pre-existing local smcp_sessions.db from before
            # a column existed won't get it from CREATE TABLE IF NOT EXISTS
            # (a no-op on an existing table), so add each explicitly and
            # ignore the "duplicate column" error otherwise.
            #
            # 2026-07-27 BUG FIX: `user_id` was missing from this list. A
            # smcp_sessions.db created before user_id was introduced therefore
            # kept 12 columns while save_session() supplied 13 values, and
            # every save crashed with:
            #     sqlite3.OperationalError: table smcp_sessions has 12 columns
            #     but 13 values were supplied
            # Reported from a real local MVP run against a database file dating
            # from 2026-07-05. Adding user_id here is only half the fix — see
            # the named-column INSERT in save_session(), which is what stops
            # this class of bug recurring.
            for col, coltype in (("user_id", "TEXT"),
                                 ("payload", "TEXT"),
                                 ("app_session_id", "TEXT")):
                try:
                    con.execute(f"ALTER TABLE {TABLE} ADD COLUMN {col} {coltype}")
                except sqlite3.OperationalError:
                    pass  # column already exists

    # ── Public API ───────────────────────────────────────────────────────

    def save_session(self, analysis: dict, *, transcript: str = "",
                     source: str = "typed", operator_id: str = "",
                     engine_version: str = "", access_token: str | None = None,
                     user_id: str | None = None, payload: dict | None = None,
                     app_session_id: str | None = None) -> str:
        """Persist one analysed session; returns the new record id.

        ``analysis`` accepts either the MVP's dict (compliance_rate /
        total_utterances / counts / violations at top level) or the full
        engine output from analyse_utterances() (kpi sub-dict).

        ``operator_id`` should already be pseudonymized by the caller (see
        ``pseudonymize_operator_id``) — this layer stores whatever it's
        given verbatim. ``access_token`` / ``user_id`` are the signed-in
        user's Supabase Auth JWT and id (Increment 1, step 7); on Supabase,
        the insert is rejected by RLS unless ``user_id`` matches the token's
        subject, so both must be supplied together once auth is enabled.

        ``payload`` / ``app_session_id`` (Increment 1, step 8) let a caller
        store a richer, app-specific derived structure (e.g. the full
        dashboard's KPI/domain/heatmap/training-plan dict) addressed by its
        own id scheme, alongside the lean columns every caller gets.
        """
        kpi = analysis.get("kpi", {})
        rate = analysis.get("compliance_rate", kpi.get("compliance_rate", 0.0))
        record = {
            "source": source,
            "operator_id": operator_id,
            "transcript": transcript,
            "total_utterances": int(
                analysis.get("total_utterances", kpi.get("total_utterances", 0))),
            # None = escalated, not scored. Stored as NULL, never as 0.
            "compliance_rate": (None if rate is None else float(rate)),
            "violation_counts": analysis.get("counts", {}),
            "violations": analysis.get("violations", []),
            "engine_version": engine_version,
            "user_id": user_id,
            "payload": payload,
            "app_session_id": app_session_id,
        }

        if self.backend == "supabase":
            r = requests.post(self._sb_endpoint(), timeout=10,
                              headers=self._sb_headers("return=representation",
                                                        access_token=access_token),
                              data=json.dumps(record))
            if r.status_code not in (200, 201):
                raise StorageError(f"Supabase insert failed "
                                   f"(HTTP {r.status_code}): {r.text[:300]}")
            return r.json()[0]["id"]

        rid = str(uuid.uuid4())
        # 2026-07-27: columns are now NAMED explicitly rather than relying on
        # positional `INSERT INTO t VALUES (...)`.
        #
        # Why this matters more than the crash it fixes: ALTER TABLE ADD COLUMN
        # appends to the END of a table's column order, but this table's
        # declared order puts user_id BEFORE payload/app_session_id. So on any
        # database migrated by the loop in _init_sqlite(), the physical column
        # order is (..., engine_version, payload, app_session_id, user_id)
        # while the tuple below is ordered (..., engine_version, user_id,
        # payload, app_session_id). A positional INSERT would have silently
        # written user_id into payload, payload into app_session_id, and
        # app_session_id into user_id — three columns of corrupted data, no
        # error raised. Naming the columns makes physical order irrelevant.
        with sqlite3.connect(self.sqlite_path) as con:
            con.execute(
                f"""INSERT INTO {TABLE} (
                        id, created_at, source, operator_id, transcript,
                        total_utterances, compliance_rate, violation_counts,
                        violations, engine_version, user_id, payload,
                        app_session_id
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, _now_iso(), record["source"], record["operator_id"],
                 record["transcript"], record["total_utterances"],
                 record["compliance_rate"],
                 json.dumps(record["violation_counts"]),
                 json.dumps(record["violations"]),
                 record["engine_version"], record["user_id"],
                 json.dumps(record["payload"]) if record["payload"] is not None else None,
                 record["app_session_id"]),
            )
        return rid

    def list_sessions(self, limit: int = 50, *,
                       access_token: str | None = None,
                       include_payload: bool = False) -> list[dict]:
        """Newest-first session summaries (no transcript / violation detail
        unless ``include_payload=True``, which adds the ``payload`` and
        ``app_session_id`` columns — used by callers, like the full
        dashboard, that need their own richer derived structure without a
        second round-trip per session).

        On Supabase, pass the signed-in user's ``access_token`` so RLS scopes
        results correctly: cadets see only their own sessions, instructors
        see every session (see ``is_instructor()`` in supabase_schema.sql).
        """
        cols = _SUMMARY_COLS + ",payload,app_session_id" if include_payload else _SUMMARY_COLS
        if self.backend == "supabase":
            r = requests.get(
                f"{self._sb_endpoint()}?select={cols}"
                f"&order=created_at.desc&limit={int(limit)}",
                headers=self._sb_headers(access_token=access_token), timeout=10)
            if r.status_code not in (200, 206):
                raise StorageError(f"Supabase list failed "
                                   f"(HTTP {r.status_code}): {r.text[:300]}")
            return r.json()

        with sqlite3.connect(self.sqlite_path) as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(
                f"SELECT {cols} FROM {TABLE} "
                f"ORDER BY created_at DESC LIMIT ?", (int(limit),)).fetchall()
        out = []
        for row in rows:
            d = dict(row)
            d["violation_counts"] = json.loads(d.get("violation_counts") or "{}")
            if include_payload and d.get("payload"):
                d["payload"] = json.loads(d["payload"])
            out.append(d)
        return out

    def get_session(self, session_id: str, *,
                     access_token: str | None = None) -> dict | None:
        """Full record (including transcript and violation detail) or None,
        looked up by Supabase's own row id.

        On Supabase, RLS returns nothing if the requesting user (via
        ``access_token``) isn't the owner and isn't an instructor.
        """
        if self.backend == "supabase":
            r = requests.get(f"{self._sb_endpoint()}?id=eq.{session_id}&select=*",
                             headers=self._sb_headers(access_token=access_token),
                             timeout=10)
            if r.status_code not in (200, 206):
                raise StorageError(f"Supabase get failed "
                                   f"(HTTP {r.status_code}): {r.text[:300]}")
            rows = r.json()
            return rows[0] if rows else None

        with sqlite3.connect(self.sqlite_path) as con:
            con.row_factory = sqlite3.Row
            row = con.execute(f"SELECT * FROM {TABLE} WHERE id=?",
                              (session_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["violation_counts"] = json.loads(d.get("violation_counts") or "{}")
        d["violations"] = json.loads(d.get("violations") or "[]")
        if d.get("payload"):
            d["payload"] = json.loads(d["payload"])
        return d

    def get_session_by_app_id(self, app_session_id: str, *,
                               access_token: str | None = None) -> dict | None:
        """Same as ``get_session``, but looked up by the caller's own
        ``app_session_id`` instead of Supabase's row id (Increment 1, step 8
        — the full dashboard addresses sessions by its own generated id)."""
        if self.backend == "supabase":
            r = requests.get(
                f"{self._sb_endpoint()}?app_session_id=eq.{app_session_id}&select=*",
                headers=self._sb_headers(access_token=access_token), timeout=10)
            if r.status_code not in (200, 206):
                raise StorageError(f"Supabase get failed "
                                   f"(HTTP {r.status_code}): {r.text[:300]}")
            rows = r.json()
            row = rows[0] if rows else None
        else:
            with sqlite3.connect(self.sqlite_path) as con:
                con.row_factory = sqlite3.Row
                row = con.execute(f"SELECT * FROM {TABLE} WHERE app_session_id=?",
                                  (app_session_id,)).fetchone()
            row = dict(row) if row is not None else None
        if row is None:
            return None
        d = dict(row)
        # 2026-08-25 BUG FIX: this method serves BOTH backends, and they hand
        # back JSON columns in different shapes. SQLite stores them as TEXT, so
        # they arrive as strings needing json.loads(); Supabase stores them as
        # jsonb and PostgREST has already parsed them into dicts/lists. The old
        # line called json.loads() unconditionally, which was fine while the
        # project ran on SQLite but raised
        #     TypeError: the JSON object must be str, bytes or bytearray, not dict
        # the moment Supabase was configured — crashing every "Load" from the
        # session history. `violations` and `payload` below already had the
        # isinstance guard; `violation_counts` was simply missed.
        d["violation_counts"] = _maybe_json(d.get("violation_counts"), {})
        d["violations"]       = _maybe_json(d.get("violations"), [])
        if d.get("payload") and isinstance(d["payload"], str):
            d["payload"] = json.loads(d["payload"])
        return d

    def delete_session(self, session_id: str, *,
                        access_token: str | None = None) -> None:
        """Delete one session by Supabase's own row id. RLS restricts this
        to the owning user (see supabase_schema.sql's "delete own session")."""
        if self.backend == "supabase":
            r = requests.delete(f"{self._sb_endpoint()}?id=eq.{session_id}",
                                headers=self._sb_headers(access_token=access_token),
                                timeout=10)
            if r.status_code not in (200, 204):
                raise StorageError(f"Supabase delete failed "
                                   f"(HTTP {r.status_code}): {r.text[:300]}")
            return
        with sqlite3.connect(self.sqlite_path) as con:
            con.execute(f"DELETE FROM {TABLE} WHERE id=?", (session_id,))

    def delete_session_by_app_id(self, app_session_id: str, *,
                                  access_token: str | None = None) -> None:
        """Same as ``delete_session``, but by ``app_session_id``."""
        if self.backend == "supabase":
            r = requests.delete(
                f"{self._sb_endpoint()}?app_session_id=eq.{app_session_id}",
                headers=self._sb_headers(access_token=access_token), timeout=10)
            if r.status_code not in (200, 204):
                raise StorageError(f"Supabase delete failed "
                                   f"(HTTP {r.status_code}): {r.text[:300]}")
            return
        with sqlite3.connect(self.sqlite_path) as con:
            con.execute(f"DELETE FROM {TABLE} WHERE app_session_id=?",
                       (app_session_id,))

    def migrate_sqlite_to_supabase(self, *, service_role_key: str | None = None) -> int:
        """Push every local SQLite session up to Supabase (call once after
        creating the Supabase project). Returns number migrated.

        Since Increment 1 step 7, ``smcp_sessions`` RLS only allows an
        authenticated user to insert a row with their own ``user_id`` — old
        local sessions predate any user_id, so this needs the Supabase
        **service_role** key (Project Settings -> API -> service_role,
        never expose this to a browser) to bypass RLS for the one-time bulk
        import. Pass it explicitly; it is not read from secrets.toml.
        """
        if self.backend != "supabase":
            raise StorageError("Configure Supabase first — store is on SQLite.")
        if not service_role_key:
            raise StorageError(
                "Pass service_role_key= (Project Settings -> API -> "
                "service_role) — required to bulk-insert rows with no "
                "user_id under the current RLS policies.")
        if not self.sqlite_path.exists():
            return 0
        with sqlite3.connect(self.sqlite_path) as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(f"SELECT * FROM {TABLE}").fetchall()
        n = 0
        headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        }
        for row in rows:
            d = dict(row)
            payload = {
                "created_at": d["created_at"],
                "source": d["source"], "operator_id": d["operator_id"],
                "transcript": d["transcript"],
                "total_utterances": d["total_utterances"],
                "compliance_rate": d["compliance_rate"],
                "violation_counts": json.loads(d.get("violation_counts") or "{}"),
                "violations": json.loads(d.get("violations") or "[]"),
                "engine_version": d["engine_version"],
                "user_id": d.get("user_id"),
                "app_session_id": d.get("app_session_id"),
                "payload": (json.loads(d["payload"])
                            if d.get("payload") else None),
            }
            r = requests.post(self._sb_endpoint(), timeout=10,
                              headers=headers, data=json.dumps(payload))
            if r.status_code in (200, 201):
                n += 1
        return n
