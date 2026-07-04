"""
visitor_tracker.py — Persistent visitor analytics for the SMCP Dashboard.

Stores every unique session in a local SQLite database:
    data/visitors.db

What is recorded per visit:
    session_id   — Streamlit's internal session UUID (deduplicates reruns)
    ip_address   — client IP (from X-Forwarded-For / st.context headers)
    user_agent   — browser/device string
    first_seen   — UTC timestamp of first request in this session
    last_seen    — UTC timestamp of most-recent request
    page         — last page the visitor was on
    country      — resolved via ip-api.com (free, cached by IP)
    country_code — ISO 3166-1 alpha-2 code
    city         — city name
    is_new       — 1 if this IP has never been seen before, else 0

Geolocation notes:
    • ip-api.com free tier: 45 req/min, HTTP only, no key required.
    • Results are cached by IP address in the DB — each unique IP is only
      looked up once, so the rate limit is almost never a concern.
    • Local/loopback IPs (127.0.0.1, ::1) are skipped gracefully.
    • A 2-second timeout prevents slow lookups from blocking the UI.

Admin metrics (get_weekly_report) — ready to surface in an admin panel:
    • Total sessions & unique IPs for any date range
    • New vs returning visitor breakdown
    • Top 10 countries
    • Hourly heat-map (UTC)
    • Peak day of week
    • Page popularity
"""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Optional

try:
    import requests as _requests
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

# ── Database path ──────────────────────────────────────────────────────────────
_DB_PATH = os.path.join(os.path.dirname(__file__), "visitors.db")
_DB_LOCK = threading.Lock()          # serialise concurrent writes

# ── Local / private IP prefixes — never geolocate these ─────────────────────
_LOCAL_IPS = {"127.0.0.1", "::1", "localhost", "0.0.0.0", "", "unknown"}


# ══════════════════════════════════════════════════════════════════════════════
# Schema initialisation
# ══════════════════════════════════════════════════════════════════════════════

def _init_db(conn: sqlite3.Connection) -> None:
    """Create tables if they don't exist (idempotent)."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS visits (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT    NOT NULL UNIQUE,
            ip_address      TEXT,
            user_agent      TEXT,
            first_seen      TEXT    NOT NULL,
            last_seen       TEXT    NOT NULL,
            page            TEXT,
            country         TEXT    DEFAULT '',
            country_code    TEXT    DEFAULT '',
            city            TEXT    DEFAULT '',
            is_new          INTEGER DEFAULT 1
        );

        CREATE INDEX IF NOT EXISTS idx_visits_ip   ON visits(ip_address);
        CREATE INDEX IF NOT EXISTS idx_visits_date ON visits(first_seen);

        CREATE TABLE IF NOT EXISTS page_events (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            page       TEXT NOT NULL,
            ts         TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_page_events_ts ON page_events(ts);
    """)
    conn.commit()


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    _init_db(conn)
    return conn


# ══════════════════════════════════════════════════════════════════════════════
# Geolocation  (ip-api.com, free tier, cached)
# ══════════════════════════════════════════════════════════════════════════════

def _geolocate(ip: str) -> tuple[str, str, str]:
    """
    Return (country, country_code, city) for *ip*.
    Falls back to ('', '', '') on any error or if requests isn't installed.
    """
    if not _HAS_REQUESTS or ip in _LOCAL_IPS:
        return ("Local", "LO", "Localhost") if ip in _LOCAL_IPS else ("", "", "")

    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,country,countryCode,city"
        resp = _requests.get(url, timeout=2)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success":
                return (
                    data.get("country", ""),
                    data.get("countryCode", ""),
                    data.get("city", ""),
                )
    except Exception:
        pass
    return ("", "", "")


def _resolve_geo(ip: str, conn: sqlite3.Connection) -> tuple[str, str, str]:
    """
    Check the cache (DB) first; only call ip-api.com for brand-new IPs.
    """
    if ip in _LOCAL_IPS:
        return ("Local", "LO", "Localhost")

    # Cache hit?
    row = conn.execute(
        "SELECT country, country_code, city FROM visits "
        "WHERE ip_address = ? AND country != '' LIMIT 1",
        (ip,),
    ).fetchone()
    if row:
        return row["country"], row["country_code"], row["city"]

    return _geolocate(ip)


# ══════════════════════════════════════════════════════════════════════════════
# Public API
# ══════════════════════════════════════════════════════════════════════════════

def record_visit(
    session_id: str,
    ip: str,
    user_agent: str,
    page: str,
) -> None:
    """
    Record (or update) a visit.  Safe to call on every Streamlit rerun —
    INSERT OR IGNORE deduplicates by session_id; only last_seen + page update.

    Call this at the top of main() so every navigation event is captured.
    """
    ip = (ip or "unknown").split(",")[0].strip()   # take first from X-Forwarded-For
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    with _DB_LOCK:
        conn = _get_conn()
        try:
            existing = conn.execute(
                "SELECT id, country FROM visits WHERE session_id = ?",
                (session_id,),
            ).fetchone()

            if existing is None:
                # ── New session ───────────────────────────────────────────────
                # Is this IP returning or brand-new?
                prior = conn.execute(
                    "SELECT COUNT(*) AS n FROM visits WHERE ip_address = ?",
                    (ip,),
                ).fetchone()["n"]
                is_new = 0 if prior > 0 else 1

                # Resolve geo (cached or fresh lookup)
                country, code, city = _resolve_geo(ip, conn)

                conn.execute(
                    """INSERT OR IGNORE INTO visits
                       (session_id, ip_address, user_agent, first_seen, last_seen,
                        page, country, country_code, city, is_new)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (session_id, ip, user_agent, now, now,
                     page, country, code, city, is_new),
                )
            else:
                # ── Returning rerun — just refresh last_seen + page ───────────
                conn.execute(
                    "UPDATE visits SET last_seen = ?, page = ? WHERE session_id = ?",
                    (now, page, session_id),
                )

            # Always log the page event (for tab-popularity tracking)
            conn.execute(
                "INSERT INTO page_events (session_id, page, ts) VALUES (?,?,?)",
                (session_id, page, now),
            )

            conn.commit()
        finally:
            conn.close()


# ── Simple counters (used by the sidebar widget) ───────────────────────────

def get_total_sessions() -> int:
    """All-time unique session count."""
    try:
        with _DB_LOCK:
            conn = _get_conn()
            n = conn.execute("SELECT COUNT(*) FROM visits").fetchone()[0]
            conn.close()
            return n
    except Exception:
        return 0


def get_sessions_today() -> int:
    """Sessions whose first_seen is today (UTC)."""
    try:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with _DB_LOCK:
            conn = _get_conn()
            n = conn.execute(
                "SELECT COUNT(*) FROM visits WHERE first_seen LIKE ?",
                (f"{today}%",),
            ).fetchone()[0]
            conn.close()
            return n
    except Exception:
        return 0


# ══════════════════════════════════════════════════════════════════════════════
# Admin report  (ready for the admin panel when login is re-enabled)
# ══════════════════════════════════════════════════════════════════════════════

def get_weekly_report(weeks_back: int = 0) -> dict:
    """
    Return a dict of metrics for the *weeks_back*-th completed ISO week
    (0 = current/rolling 7 days, 1 = last full week, etc.).

    Keys returned:
        period_label        str   e.g. "19 May – 25 May 2026"
        total_sessions      int
        unique_ips          int
        new_visitors        int
        returning_visitors  int
        top_countries       list[dict]   [{country, code, sessions}]
        hourly_heatmap      list[int]    24 values (UTC hours 0–23)
        daily_breakdown     list[dict]   [{date, sessions}] × 7
        top_pages           list[dict]   [{page, views}]
        peak_hour           int          UTC hour with most traffic
        peak_day            str          e.g. "Tuesday"
    """
    now_utc = datetime.now(timezone.utc)
    end_dt  = now_utc - timedelta(weeks=weeks_back)
    start_dt = end_dt - timedelta(days=7)

    start_str = start_dt.strftime("%Y-%m-%d")
    end_str   = end_dt.strftime("%Y-%m-%d")
    period_label = (
        f"{start_dt.strftime('%d %b')} – {end_dt.strftime('%d %b %Y')}"
    )

    try:
        with _DB_LOCK:
            conn = _get_conn()

            # ── Core counts ──────────────────────────────────────────────────
            row = conn.execute(
                """SELECT
                       COUNT(*)              AS total_sessions,
                       COUNT(DISTINCT ip_address) AS unique_ips,
                       SUM(is_new)           AS new_visitors
                   FROM visits
                   WHERE first_seen >= ? AND first_seen < ?""",
                (start_str, end_str),
            ).fetchone()

            total    = row["total_sessions"] or 0
            unique   = row["unique_ips"]     or 0
            new_v    = row["new_visitors"]   or 0
            return_v = total - new_v

            # ── Top countries ────────────────────────────────────────────────
            top_countries = [
                dict(r) for r in conn.execute(
                    """SELECT country, country_code AS code, COUNT(*) AS sessions
                       FROM visits
                       WHERE first_seen >= ? AND first_seen < ?
                         AND country != '' AND country != 'Local'
                       GROUP BY country ORDER BY sessions DESC LIMIT 10""",
                    (start_str, end_str),
                ).fetchall()
            ]

            # ── Hourly heat-map ──────────────────────────────────────────────
            hour_rows = conn.execute(
                """SELECT CAST(SUBSTR(first_seen, 12, 2) AS INTEGER) AS hr,
                          COUNT(*) AS n
                   FROM visits
                   WHERE first_seen >= ? AND first_seen < ?
                   GROUP BY hr""",
                (start_str, end_str),
            ).fetchall()
            hourly = [0] * 24
            for r in hour_rows:
                if 0 <= r["hr"] <= 23:
                    hourly[r["hr"]] = r["n"]
            peak_hour = hourly.index(max(hourly)) if any(hourly) else 0

            # ── Daily breakdown ──────────────────────────────────────────────
            daily_rows = conn.execute(
                """SELECT SUBSTR(first_seen, 1, 10) AS date, COUNT(*) AS sessions
                   FROM visits
                   WHERE first_seen >= ? AND first_seen < ?
                   GROUP BY date ORDER BY date""",
                (start_str, end_str),
            ).fetchall()
            daily = [dict(r) for r in daily_rows]

            # Peak day of week
            if daily:
                peak_date = max(daily, key=lambda x: x["sessions"])["date"]
                peak_day  = datetime.fromisoformat(peak_date).strftime("%A")
            else:
                peak_day = "—"

            # ── Top pages ────────────────────────────────────────────────────
            page_rows = conn.execute(
                """SELECT page, COUNT(*) AS views
                   FROM page_events
                   WHERE ts >= ? AND ts < ?
                   GROUP BY page ORDER BY views DESC LIMIT 10""",
                (start_str, end_str),
            ).fetchall()
            top_pages = [dict(r) for r in page_rows]

            conn.close()

        return {
            "period_label":       period_label,
            "total_sessions":     total,
            "unique_ips":         unique,
            "new_visitors":       new_v,
            "returning_visitors": return_v,
            "top_countries":      top_countries,
            "hourly_heatmap":     hourly,
            "daily_breakdown":    daily,
            "top_pages":          top_pages,
            "peak_hour":          peak_hour,
            "peak_day":           peak_day,
        }

    except Exception as exc:
        return {"error": str(exc), "period_label": period_label,
                "total_sessions": 0, "unique_ips": 0,
                "new_visitors": 0, "returning_visitors": 0,
                "top_countries": [], "hourly_heatmap": [0]*24,
                "daily_breakdown": [], "top_pages": [],
                "peak_hour": 0, "peak_day": "—"}
