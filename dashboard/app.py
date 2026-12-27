import re
import sys
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd


def _reload_after_update() -> None:
    """Streamlit Cloud swaps the files under a running server. Python keeps the old
    modules in memory, and the new page then fails with an ImportError (2026-07 and
    2026-12-27). When this project's files have changed, forget the old modules."""
    root = Path(__file__).resolve().parent.parent
    ours = ("smcp_analysis", "components", "data", "smcp_data", "analysis")
    stamp = max((p.stat().st_mtime_ns, str(p)) for d in (root / "smcp_analysis", root / "dashboard")
                for p in d.rglob("*") if p.suffix in (".py", ".json") and "sessions" not in p.parts)
    before = getattr(sys, "_smcp_files", None)
    sys._smcp_files = stamp
    if before == stamp:
        return
    stale = [n for n in list(sys.modules) if n.split(".")[0] in ours]
    if stale:
        for name in stale:
            sys.modules.pop(name, None)
        st.cache_resource.clear()
        st.cache_data.clear()


_reload_after_update()
from components.loader import inject_css, inject_login_css, html
from data import session_store
from data import visitor_tracker
from data.sample_session import (
    SESSION_META     as _SAMPLE_SESSION_META,
    UTTERANCES       as _SAMPLE_UTTERANCES,
    VIOLATIONS       as _SAMPLE_VIOLATIONS,
    DOMAIN_SCORES    as _SAMPLE_DOMAIN_SCORES,
    THEME_SCORES     as _SAMPLE_THEME_SCORES,
    HEATMAP_DATA     as _SAMPLE_HEATMAP_DATA,
    KPI_SUMMARY      as _SAMPLE_KPI_SUMMARY,
    SESSION_TREND    as _SAMPLE_SESSION_TREND,
    THEME_TREND      as _SAMPLE_THEME_TREND,
    DOMAIN_TREND     as _SAMPLE_DOMAIN_TREND,
    VIOLATION_FREQUENCY as _SAMPLE_VIOLATION_FREQUENCY,
    SCORECARD        as _SAMPLE_SCORECARD,
    TRAINING_PLAN    as _SAMPLE_TRAINING_PLAN,
)

# ── Real auth (Increment 1, step 7/8 — data.session_store already imports
# smcp_analysis and inserts the project root onto sys.path as a side effect
# of the import above; done again here explicitly so this doesn't depend on
# that import ordering). ────────────────────────────────────────────────────
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
from smcp_analysis import auth as smcp_auth  # noqa: E402
# 2026-07: shared with mvp/app.py (HANDOVER.md "borrow from main" #2) — moved
# to smcp_analysis/text_parsing.py so both apps use the same parser instead
# of maintaining two copies of the same regex.
from smcp_analysis.text_parsing import parse_transcript_text  # noqa: E402
from smcp_analysis.text_parsing import split_speaker_label as _split_speaker_label  # noqa: E402


def _supabase_creds() -> tuple[str | None, str | None]:
    """(SUPABASE_URL, SUPABASE_KEY) from secrets.toml, or (None, None)."""
    try:
        return st.secrets.get("SUPABASE_URL"), st.secrets.get("SUPABASE_KEY")
    except Exception:  # no secrets file — env vars / sqlite fallback still apply
        return None, None


# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SMCP Compliance Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()
html('<meta name="viewport" content="width=device-width, initial-scale=1.0">')

# ── Session state ─────────────────────────────────────────────────────────────
# Increment 1, step 7/8: real auth via Supabase, no more hardcoded USERS dict
# or always-True stub. Auth is only enforced once Supabase is actually
# configured (session_store.backend() == "supabase") — the local SQLite
# fallback stays open so the dashboard is still testable offline, same
# convention as mvp/app.py.
try:
    _auth_required = session_store.backend() == "supabase"
except session_store.StorageError:
    st.error("The sign-in service cannot be reached, so the dashboard is closed for now. "
             "Try again in a few minutes. If this continues, the Supabase project may be paused.")
    st.stop()
_defaults = {
    "authenticated":  not _auth_required,
    "gdpr_accepted":  not _auth_required,
    "auth_user":      None,      # smcp_auth.AuthUser | None
    "current_user":   None,
    "active_page":    "Home",
    "login_error":    False,
    "login_mode":     "login",   # "login" | "reset"
    "reset_sent":     False,
    "loaded_session": None,      # dict built by _build_session_data(), or None
    "session_history": [],       # list of summary records for each analysed session
    "pending_load_id": None,     # session_id to load from disk on next rerun
}
for key, val in _defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── On first load (or after logout) sync history from disk ───────────────────
if not st.session_state.session_history:
    st.session_state.session_history = session_store.load_history()

# ── Load a session from disk if a history button was clicked ─────────────────
if st.session_state.pending_load_id:
    _loaded = session_store.load_session(st.session_state.pending_load_id)
    if _loaded:
        st.session_state.loaded_session = _loaded
    st.session_state.pending_load_id = None


# ═════════════════════════════════════════════════════════════════════════════
# SESSION DATA HELPERS
# ═════════════════════════════════════════════════════════════════════════════

def _get_sd(key):
    """Return value from the currently-loaded session, or fall back to sample data."""
    ls = st.session_state.get("loaded_session")
    if ls and key in ls:
        return ls[key]
    # Map key → sample module constant
    _sample_map = {
        "SESSION_META":        _SAMPLE_SESSION_META,
        "UTTERANCES":          _SAMPLE_UTTERANCES,
        "VIOLATIONS":          _SAMPLE_VIOLATIONS,
        "DOMAIN_SCORES":       _SAMPLE_DOMAIN_SCORES,
        "THEME_SCORES":        _SAMPLE_THEME_SCORES,
        "HEATMAP_DATA":        _SAMPLE_HEATMAP_DATA,
        "KPI_SUMMARY":         _SAMPLE_KPI_SUMMARY,
        "SESSION_TREND":       _SAMPLE_SESSION_TREND,
        "THEME_TREND":         _SAMPLE_THEME_TREND,
        "DOMAIN_TREND":        _SAMPLE_DOMAIN_TREND,
        "VIOLATION_FREQUENCY": _SAMPLE_VIOLATION_FREQUENCY,
        "SCORECARD":           _SAMPLE_SCORECARD,
        "TRAINING_PLAN":       _SAMPLE_TRAINING_PLAN,
    }
    return _sample_map.get(key)


def _build_session_data(result, meta, fname):
    """
    Convert analyse_utterances() output + form metadata into the data structures
    expected by all dashboard pages, and return a single dict to store in
    st.session_state.loaded_session.
    """
    from datetime import datetime
    import uuid

    raw_utts  = result["utterances"]
    raw_viols = result["violations"]
    raw_kpi   = result["kpi"]
    raw_themes = result.get("theme_scores", {}) or {}

    # ── Session identifiers ───────────────────────────────────────────────────
    now = datetime.now()
    # 2026-08-26 FIX: was f"SES-U{int(now.timestamp()) % 10000:04d}" —
    # truncated to whole SECONDS. Fine for one manual upload at a time, but
    # batch upload (added 2026-08-25) calls this once per file inside a tight
    # for-loop, so two files analysed in the same wall-clock second got the
    # IDENTICAL session_id. That produced two session_store history rows
    # keyed by the same app_session_id, and the sidebar renders one
    # st.button(key=f"hist_load_{rec['session_id']}") per history row —
    # duplicate keys → StreamlitDuplicateElementKey, reproduced exactly by
    # "analysing two scenarios" (two files) in one batch. uuid4 has no
    # dependency on timing, so two calls a microsecond apart can't collide.
    session_id   = f"SES-U{uuid.uuid4().hex[:8].upper()}"
    session_date = str(meta.get("session_date", now.date()))
    operator_id  = meta.get("operator_id", "Unknown") or "Unknown"

    # ── UTTERANCES (dashboard format) ─────────────────────────────────────────
    UTTERANCES = []
    for i, u in enumerate(raw_utts):
        viols = [
            {
                "variable_id": v["variable_id"],
                "theme":       v["theme"],
                "domain":      v["domain"],
                "risk":        v["risk"],
                "description": v["description"],
                "expected":    v.get("expected_smcp", "See SMCP guidelines"),
            }
            for v in u["violations"]
        ]
        # No time in the upload: say which turn it was, never invent a clock time.
        ts = u.get("timestamp", "") or f"Turn {i + 1}"
        scored = u.get("scored", True)
        UTTERANCES.append({
            "id":        f"U{i + 1:02d}",
            "time":      ts,
            "speaker":   u["speaker"],
            "text":      u["text"],
            # An unscored context turn is not "compliant" — it was never
            # assessed. Marking it True would let the vessel side inflate any
            # view that counts compliant turns.
            "scored":    scored,
            "compliant": bool(scored) and not u["violations"],
            "violations": viols,
        })

    # ── VIOLATIONS (flat list) ────────────────────────────────────────────────
    VIOLATIONS = []
    for i, u in enumerate(raw_utts):
        ts = u.get("timestamp", "") or f"Turn {i + 1}"
        for v in u["violations"]:
            VIOLATIONS.append({
                "utterance_id":   f"U{i + 1:02d}",
                "time":           ts,
                "speaker":        u["speaker"],
                "utterance_text": u["text"],
                "variable_id":    v["variable_id"],
                "theme":          v["theme"],
                "domain":         v["domain"],
                "risk":           v["risk"],
                "description":    v["description"],
                "expected":       v.get("expected_smcp", ""),
            })

    # ── DOMAIN_SCORES ─────────────────────────────────────────────────────────
    ALL_DOMAINS = [
        "Traffic Organisation", "Navigational Assistance",
        "Port Operations", "Emergency Response", "Coordinated SAR Operations",
    ]
    weights = {"Critical": 3, "High": 2, "Advisory": 1}
    # Penalties are spread over the turns that were actually assessed. Using the
    # full turn count while a speaker filter is active would halve every domain
    # penalty and flatter the operator.
    n = max(sum(1 for u in raw_utts if u.get("scored", True)), 1)
    penalty = {d: 0.0 for d in ALL_DOMAINS}
    for v in raw_viols:
        d = v.get("domain", "Traffic Organisation")
        if d in penalty:
            penalty[d] += weights.get(v["risk"], 1)
    # Escalated sessions are not scored, and a domain or theme no working check
    # belongs to has no score either. Both are None, shown as "—", never 100%.
    escalated = bool(result.get("escalated"))
    cells = {tuple(c) for c in result.get("diagnostics", {}).get("judged_cells", [])}
    judged_domains = {d for _, d in cells} if cells else set(ALL_DOMAINS)
    DOMAIN_SCORES = {
        d: (None if escalated or d not in judged_domains
            else round(max(30.0, 100.0 - (penalty[d] / n * 33.3)), 1))
        for d in ALL_DOMAINS
    }

    # ── THEME_SCORES ──────────────────────────────────────────────────────────
    ALL_THEMES = [
        "Message Structure", "Message Markers", "Sentence Structure",
        "Unrecommended Practices", "Prowords & Preventing Ambiguity",
        "Communication Codes", "Communication Style",
    ]
    THEME_SCORES = {t: raw_themes.get(t) for t in ALL_THEMES}

    # ── HEATMAP_DATA ──────────────────────────────────────────────────────────
    DOMAIN_ABBREV = {
        "Traffic Organisation":      "Traffic Org.",
        "Navigational Assistance":   "Nav. Assistance",
        "Port Operations":           "Port Ops.",
        "Emergency Response":        "Emergency Resp.",
        "Coordinated SAR Operations":"SAR Ops.",
    }
    exercisable = cells
    if not cells:                       # Phase 1 engine: its own rule table
        try:
            from analysis.smcp_checker import RULES
            exercisable = {(r["theme"], r["domain"]) for r in RULES}
        except Exception:
            exercisable = set()

    matrix = []
    for theme in ALL_THEMES:
        row = []
        for domain in ALL_DOMAINS:
            if escalated or (theme, domain) not in exercisable:
                row.append(None)
            else:
                matching = [
                    v for v in raw_viols
                    if v["theme"] == theme and v["domain"] == domain
                ]
                if not matching:
                    row.append(100.0)
                else:
                    pen = sum(weights.get(v["risk"], 1) for v in matching)
                    score = max(0.0, 100.0 - pen / n * 50)
                    row.append(round(score, 1))
        matrix.append(row)

    HEATMAP_DATA = {
        "themes":  ALL_THEMES,
        "domains": [DOMAIN_ABBREV[d] for d in ALL_DOMAINS],
        "matrix":  matrix,
    }

    # ── KPI_SUMMARY ───────────────────────────────────────────────────────────
    # 2026-08-24: the headline is now the graded check-level rate. The old
    # all-or-nothing figure is still shown, but as "Clean Turns" — labelled for
    # what it actually measures instead of masquerading as overall compliance.
    cr          = raw_kpi.get("check_compliance_rate", raw_kpi["compliance_rate"])
    checks_run  = raw_kpi.get("checks_run", 0)
    checks_pass = raw_kpi.get("checks_passed", 0)
    clean_utt   = raw_kpi.get("clean_utterances", 0)
    total_utt   = raw_kpi.get("total_utterances", 0)
    domains_hit = len({v["domain"] for v in raw_viols})
    KPI_SUMMARY = {
        "compliance_rate":     cr,
        "compliance_delta":    (f"{checks_pass} of {checks_run} checks passed"
                                if checks_run else "Uploaded session"),
        "scoring_status":      "escalated" if escalated else "scored",
        "checks_not_evaluable": raw_kpi.get("checks_not_evaluable", 0),
        "checks_errored":      raw_kpi.get("checks_errored", 0),
        "compliance_dir":      ("neutral" if cr is None else "up" if cr >= 80 else "down"),
        "clean_turns":         f"{clean_utt} / {total_utt}",
        "clean_turns_delta":   "turns with no deviation",
        "clean_turns_dir":     "up" if clean_utt == total_utt else "down",
        "clean_turn_rate":     raw_kpi.get("clean_turn_rate",
                                            raw_kpi["compliance_rate"]),
        "checks_run":          checks_run,
        "checks_passed":       checks_pass,
        "critical_violations": raw_kpi["critical_violations"],
        "critical_delta":      f"{raw_kpi['critical_violations']} found",
        "critical_dir":        "neutral" if raw_kpi["critical_violations"] == 0 else "down",
        "high_violations":     raw_kpi["high_violations"],
        "high_delta":          f"{raw_kpi['high_violations']} found",
        "high_dir":            "neutral",
        "advisory_violations": raw_kpi["advisory_violations"],
        "advisory_delta":      f"{raw_kpi['advisory_violations']} found",
        "advisory_dir":        "neutral",
        "domains_affected":    f"{domains_hit} / 5",
        "domains_delta":       f"{domains_hit} domains",
        "domains_dir":         "up",
    }

    # ── SESSION_META ──────────────────────────────────────────────────────────
    SESSION_META = {
        "session_id":   session_id,
        "date":         session_date,
        "operator":     operator_id,
        "vessel_name":  meta.get("vts_centre") or fname,
        "mmsi":         "—",
        "call_sign":    "—",
        "vessel_type":  "—",
        "scenario":     meta.get("scenario", "VHF Practice"),
        "channel":      "—",
        "duration_min": None,
        "source":       meta.get("source", "transcript"),
        "asr":          meta.get("asr"),
        "start_time":   (raw_utts[0].get("timestamp", "00:00:00")
                         if raw_utts else "00:00:00"),
    }

    # ── Trend entries: THIS session only. The Trend tab assembles the line from
    # the operator's other stored sessions (_operator_trend); until 2026-12-24
    # it was padded with the demo operator's figures, which read as real history.
    SESSION_TREND = [{
        "session":    session_id,
        "date":       session_date,
        "compliance": cr,
        "critical":   raw_kpi["critical_violations"],
        "high":       raw_kpi["high_violations"],
        "advisory":   raw_kpi["advisory_violations"],
    }]

    # ── THEME_TREND ───────────────────────────────────────────────────────────
    THEME_TREND = [{"session": session_id, **THEME_SCORES}]

    # ── DOMAIN_TREND ─────────────────────────────────────────────────────────
    DOMAIN_TREND = [{"session": session_id, "date": session_date, **DOMAIN_SCORES}]

    # ── VIOLATION_FREQUENCY ───────────────────────────────────────────────────
    freq: dict = {}
    for v in raw_viols:
        vid = v["variable_id"]
        if vid not in freq:
            freq[vid] = {
                "variable_id": vid, "theme": v["theme"],
                "risk": v["risk"], "count": 0,
            }
        freq[vid]["count"] += 1
    VIOLATION_FREQUENCY = sorted(freq.values(), key=lambda x: -x["count"])

    # ── SCORECARD ─────────────────────────────────────────────────────────────
    risk_order_map  = {"Critical": 0, "High": 1, "Advisory": 2}
    top_gaps = sorted(
        VIOLATION_FREQUENCY,
        key=lambda x: (risk_order_map.get(x["risk"], 3), -x["count"])
    )[:3]
    for g in top_gaps:
        g.setdefault("label", f"{g['theme']} ({g['variable_id']})")

    SCORECARD = {
        "operator":            operator_id,
        "overall_compliance":  cr,
        "top_gaps":            top_gaps,
    }

    # ── TRAINING_PLAN ─────────────────────────────────────────────────────────
    _TRAINING_MODULES = {
        "V1.1": {
            "module":  "SMCP Module 1 — Message Structure & Format",
            "section": "§1.1 Standard Format",
            "action":  "Review the SMCP standard message format and identification requirements.",
            "est_minutes": 20,
        },
        "V1.2": {
            "module":  "SMCP Module 1 — Message Structure & Format",
            "section": "§1.2 Call Sign Protocol",
            "action":  "Practice initial call: repeat vessel name twice, include call sign and MMSI.",
            "est_minutes": 15,
        },
        "V2.5": {
            "module":  "SMCP Module 2 — Message Markers",
            "section": "§2.1 Request Markers",
            "action":  "Practise REQUEST / ADVISE / CONFIRM markers before information-seeking transmissions.",
            "est_minutes": 15,
        },
        # 2026-07-27: V2.7 was re-scoped from "intention marker missing" to
        # "modal verb present" (see smcp_analysis/checker.py — the rule's
        # polarity was inverted against the corpus). Remediation advice
        # updated to match; the rule now lives under Unrecommended Practices.
        "V2.7": {
            "module":  "SMCP Module 4 — Unrecommended Practices",
            "section": "§4.1 Direct Phrasing",
            "action":  "Replace modal verbs (may / might / could / should / will) with "
                       "direct statements: 'CONTACT the pilot on channel 67', not "
                       "'you may contact the pilot'.",
            "est_minutes": 15,
        },
        "V3.1": {
            "module":  "SMCP Module 3 — Sentence Structure",
            "section": "§3.1 Standard Sentence Patterns",
            "action":  "Keep transmissions under 40 words. Use fixed SMCP sentence templates.",
            "est_minutes": 20,
        },
        "V4.2": {
            "module":  "SMCP Module 4 — Unrecommended Practices",
            "section": "§4.2 Prohibited Expressions",
            # 2026-07-27: V4.2 now also flags forms of politeness (please,
            # thank you, good morning, welcome) — 98.7% of this rule's gold
            # signal in the WP4.3 corpus. Advice widened accordingly.
            "action":  "Review the list of prohibited colloquialisms and social "
                       "phrases. Drop greetings and politeness forms (please, "
                       "thank you, good morning) — they are not part of SMCP.",
            "est_minutes": 10,
        },
        "V5.1": {
            "module":  "SMCP Module 5 — Prowords & Ambiguity Prevention",
            "section": "§5.1 Proword Usage",
            "action":  "Use OVER (expecting reply) or OUT (ending) — never 'OVER AND OUT' together.",
            "est_minutes": 10,
        },
        "V5.3": {
            "module":  "SMCP Module 5 — Prowords & Ambiguity Prevention",
            "section": "§5.3 Numeral Transmission",
            "action":  "Speak all numerals digit-by-digit. Practice with mixed-numeral drills.",
            "est_minutes": 10,
        },
    }

    names = {v["variable_id"]: v["description"] for v in raw_viols}
    seen_vars: list = []
    TRAINING_PLAN   = []
    sorted_vf = sorted(
        VIOLATION_FREQUENCY,
        key=lambda x: (risk_order_map.get(x["risk"], 3), -x["count"])
    )
    for i, vf in enumerate(sorted_vf):
        vid = vf["variable_id"]
        if vid in seen_vars:
            continue
        seen_vars.append(vid)
        mod = _TRAINING_MODULES.get(GRAPH_TO_RULE.get(vid, vid), {
            "module":  f"SMCP Review — {vf['theme']}",
            "section": f"§ {vid}",
            "action":  f"Review SMCP compliance for {vf['theme']} ({vid}).",
            "est_minutes": 15,
        })
        TRAINING_PLAN.append({
            "variable_id":  vid,
            "label":        f"{names.get(vid, vf['theme'])} ({vid})",
            "theme":        vf["theme"],
            "risk":         vf["risk"],
            "module":       mod["module"],
            "section":      mod["section"],
            "action":       mod["action"],
            "est_minutes":  mod["est_minutes"],
            "priority":     i + 1,
        })

    return {
        "SESSION_META":        SESSION_META,
        "UTTERANCES":          UTTERANCES,
        "VIOLATIONS":          VIOLATIONS,
        "DOMAIN_SCORES":       DOMAIN_SCORES,
        "THEME_SCORES":        THEME_SCORES,
        "HEATMAP_DATA":        HEATMAP_DATA,
        "KPI_SUMMARY":         KPI_SUMMARY,
        "SESSION_TREND":       SESSION_TREND,
        "THEME_TREND":         THEME_TREND,
        "DOMAIN_TREND":        DOMAIN_TREND,
        "VIOLATION_FREQUENCY": VIOLATION_FREQUENCY,
        "SCORECARD":           SCORECARD,
        "TRAINING_PLAN":       TRAINING_PLAN,
        "ALERTS":              result.get("alerts", []),
        "ENGINE": {
            "name":            result.get("engine", ""),
            "version":         result.get("engine_version", ""),
            "critical_policy": result.get("diagnostics", {}).get("critical_policy", ""),
            "not_evaluable":   result.get("diagnostics", {}).get("not_evaluable", {}),
            "errors":          result.get("diagnostics", {}).get("errors", []),
            "over_expected":   result.get("diagnostics", {}).get("over_expected", ""),
            "trial_findings":  result.get("diagnostics", {}).get("trial_findings", []),
        },
        "filename":            fname,
        "analyzed_at":         now.strftime("%Y-%m-%d %H:%M"),
        "session_id":          session_id,
    }


# ═════════════════════════════════════════════════════════════════════════════
# LOGIN SCREEN
# ═════════════════════════════════════════════════════════════════════════════
def render_login():
    inject_login_css()

    html("""
    <div style="width:120px;height:60px;border:2px dashed #26a7df;
        background:rgba(38,167,223,0.06);border-radius:8px;
        display:flex;align-items:center;justify-content:center;margin:0 auto 20px;">
        <span style="font-size:0.68rem;color:#94a3b8;letter-spacing:0.5px;">
            [ Your Logo Here ]
        </span>
    </div>
    """)

    html("""
    <p style="font-size:0.8rem;color:#64748b;line-height:1.75;
        text-align:center;margin:0 0 28px;">
        An intelligent system for analysing VHF radio communication compliance
        against IMO Standard Marine Communication Phrases (SMCP).
        Identify training gaps, assess risk levels, and access personalised
        learning recommendations.
    </p>
    """)

    if st.session_state.login_mode == "login":

        html("""
        <div style="margin-bottom:22px;">
            <h2 style="font-size:1.65rem;font-weight:700;color:#0f172a;margin:0 0 4px;">
                Sign in
            </h2>
            <p style="font-size:0.82rem;color:#64748b;margin:0;">
                or
                <span style="color:#26a7df;font-weight:500;cursor:default;">
                    create an account
                </span>
            </p>
        </div>
        """)

        if st.session_state.login_error:
            html('<div class="login-error">&#9888;&#xFE0E; Invalid email or password.</div>')

        email    = st.text_input("Email",    placeholder="you@example.com", key="login_email")
        password = st.text_input("Password", placeholder="••••••••",        key="login_password", type="password")
        st.checkbox("Remember me", key="remember_me")

        if st.button("Sign In", type="primary", use_container_width=True, key="sign_in_btn"):
            url, key = _supabase_creds()
            try:
                user = smcp_auth.sign_in(url, key, email.strip(), password)
                st.session_state.auth_user     = user
                st.session_state.authenticated = True
                st.session_state.current_user  = user.display_name or user.email
                st.session_state.login_error   = False
                st.session_state.login_mode    = "login"
                st.rerun()
            except smcp_auth.AuthError:
                st.session_state.login_error = True
                st.rerun()

        html("""
        <p style="font-size:0.75rem;color:#94a3b8;text-align:center;margin:14px 0 4px;">
            No account? Ask your instructor to create one for you —
            self-signup is disabled for this pilot.
        </p>
        """)

        _, col_mid, _ = st.columns([2, 3, 2])
        with col_mid:
            if st.button("Forgot your password?", key="forgot_btn"):
                st.session_state.login_mode  = "reset"
                st.session_state.reset_sent  = False
                st.session_state.login_error = False
                st.rerun()

    else:
        html("""
        <div style="margin-bottom:22px;">
            <h2 style="font-size:1.65rem;font-weight:700;color:#0f172a;margin:0 0 4px;">
                Reset password
            </h2>
            <p style="font-size:0.82rem;color:#64748b;margin:0;">
                Enter your email and we'll send a reset link.
            </p>
        </div>
        """)

        if not st.session_state.reset_sent:
            reset_email = st.text_input("Email", placeholder="you@example.com", key="reset_email")
            if st.button("Send reset link", type="primary", use_container_width=True, key="send_reset_btn"):
                url, key = _supabase_creds()
                try:
                    smcp_auth.request_password_reset(url, key, reset_email.strip())
                except smcp_auth.AuthError:
                    pass  # never reveal whether the email exists; show the same success state
                st.session_state.reset_sent = True
                st.rerun()
        else:
            html('<div class="alert-success">&#10003; Reset link sent — check your inbox.</div>')

        _, col_mid, _ = st.columns([2, 3, 2])
        with col_mid:
            if st.button("Back to Sign In", key="back_btn"):
                st.session_state.login_mode = "login"
                st.session_state.reset_sent = False
                st.rerun()

    html("""
    <p style="font-size:0.68rem;color:#94a3b8;margin-top:28px;text-align:center;">
        SpaceTime Technologies Oy 2026
    </p>
    """)


# ═════════════════════════════════════════════════════════════════════════════
# GDPR CONSENT BANNER
# ═════════════════════════════════════════════════════════════════════════════
def render_gdpr_banner():
    html("""
    <div style="
        background:linear-gradient(135deg,#020d1a,#012a5c);
        border:1px solid rgba(38,167,223,0.25);border-radius:12px;
        padding:32px 36px;margin:60px auto;max-width:680px;text-align:center;">
        <div style="font-size:2rem;margin-bottom:14px;">&#128274;</div>
        <h3 style="color:#26a7df;font-size:1.15rem;margin-bottom:12px;">
            Data Processing Consent
        </h3>
        <p style="color:#b0c4d8;font-size:0.88rem;line-height:1.8;margin-bottom:24px;">
            This system processes operator communication data in accordance with EU GDPR.<br>
            <strong style="color:#e8edf5;">
                By continuing you confirm consent under GDPR Art.&nbsp;6(1)(a).
            </strong>
        </p>
        <p style="color:#4a6480;font-size:0.75rem;margin-bottom:20px;">
            Data is used solely for maritime communication compliance analysis
            and training purposes within this research project's framework.
        </p>
    </div>
    """)

    _, col_mid, _ = st.columns([1.5, 1, 1.5])
    with col_mid:
        if st.button("Accept &amp; Continue"):
            st.session_state.gdpr_accepted = True
            st.rerun()


# ═════════════════════════════════════════════════════════════════════════════
# HEADER BAR
# ═════════════════════════════════════════════════════════════════════════════
def _do_sign_out():
    """Single sign-out implementation, shared by every Sign Out control.

    2026-08-26: there are now three entry points — the header (top right), the
    sidebar footer (desktop), and the mobile nav's Session & Account panel.
    Keeping the state-clearing in one place means a future addition to the
    teardown (a new session_state key, say) cannot be applied to one button
    and forgotten on the others, leaving a partially signed-out session.
    """
    st.session_state.authenticated   = not _auth_required
    st.session_state.gdpr_accepted   = not _auth_required
    st.session_state.auth_user       = None
    st.session_state.current_user    = None
    st.session_state.loaded_session  = None
    st.session_state.session_history = []   # reloaded from storage on next login
    st.session_state.pending_load_id = None
    st.rerun()


def render_header():
    ls = st.session_state.get("loaded_session")
    session_id_display = ls["session_id"] if ls else "#SES-0001"
    session_badge_extra = (
        f'<div class="header-badge" style="background:rgba(46,204,113,0.12);border-color:rgba(46,204,113,0.3);">'
        f'<span style="color:#2ecc71;">&#128228; {ls["filename"]}</span>'
        f'</div>'
    ) if ls else ""
    auth_user = st.session_state.get("auth_user")
    role_badge = (
        f'<div class="header-badge">Role: <span>{auth_user.role}</span></div>'
        if auth_user else ""
    )

    html(f"""
    <div class="top-header">
        <div class="top-header-left">
            <div class="logo-mark">SC</div>
            <div>
                <div class="top-header-title">SMCP Compliance Dashboard</div>
                <div class="top-header-subtitle">
                    Standard Marine Communication Phrases &middot; Compliance Monitoring
                </div>
            </div>
        </div>
        <div class="top-header-right">
            <div class="header-badge">
                Operator: <span>{st.session_state.current_user or "&mdash;"}</span>
            </div>
            {role_badge}
            <div class="header-badge">Session ID: <span>{session_id_display}</span></div>
            {session_badge_extra}
            <div class="header-badge">
                <span class="pill pill-live">&#9679; Live</span>
            </div>
        </div>
    </div>
    """)

    # ── Sign Out, top right ───────────────────────────────────────────────────
    # 2026-08-26: the only Sign Out control used to be at the very BOTTOM of
    # the sidebar, below the session history, footer and visitor counter — on
    # a long history list that is a long scroll, and on mobile the sidebar is
    # hidden entirely, so it was unreachable. The bar above is raw HTML and
    # cannot contain a Streamlit widget, so the button is rendered as its own
    # right-aligned row directly beneath it and pulled up into the header band
    # by CSS (.header-actions).
    st.markdown('<div class="header-actions"></div>', unsafe_allow_html=True)
    _, _out_col = st.columns([8, 1])
    with _out_col:
        if st.button("⎋ Sign Out", key="header_sign_out",
                     use_container_width=True,
                     help="End this session and return to the login screen"):
            _do_sign_out()


# ═════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═════════════════════════════════════════════════════════════════════════════
NAV_ITEMS = {
    "Home":                "🏠",
    "Upload Session":      "📤",
    "Session Report":      "📊",
    "Training & Practice": "🎓",
}

# ── Training Recommendations -> Learning Module content mapping ────────────
# Maps each of the 11 live smcp_checker.py rules to the matching entry (by its
# `id` field) in research/SMCP_Learning_Module.html's VARS array, so a click
# in Training Recommendations can jump straight to the right Learning Module
# card. Built by reading both taxonomies side by side (2026-07) -- the two
# were written independently and use unrelated numbering schemes (e.g. the
# engine's V2.5 has nothing to do with the Learning Module's own "2.5"), so
# this is a hand-verified content match, not a numeric lookup.
#
# 3 of 11 rules (V2.1 question / V2.5 request-advise, both "Message Markers",
# plus V2.7) have NO matching content in the Learning Module at all -- it
# never covers the QUESTION/REQUEST/ADVISE/INSTRUCTION markers, nor the use of
# modal verbs. That's a real content gap, not a linking bug; flagged
# explicitly wherever this mapping is used rather than silently linking to
# unrelated material.
#
# 2026-07-27: V2.7 was re-scoped from "intention marker" to "modal verbs"
# (Unrecommended Practices). It remains a gap -- the Learning Module's §4
# covers slang and abbreviations but says nothing about modal/hedged phrasing.
# Worth adding as Learning Module content; tracked in the backlog rather than
# mislinked to §4.3 Slang, which is a different failure mode.
# The graph engine numbers its aspects R1-R37. Where one covers the same WP4.4
# variable as an earlier rule, it reuses that rule's training material.
GRAPH_TO_RULE = {
    "R1": "V1.2", "R2": "V1.1", "R3": "V5.1", "R4": "V5.1", "R5": "V2.1",
    "R6": "V2.5", "R7": "V2.5", "R8": "V2.5", "R9": "V2.5", "R10": "V2.5",
    "R11": "V2.5", "R15": "V3.1", "R16": "V2.7", "R17": "V4.3", "R18": "V4.3",
    "R19": "V4.2", "R20": "V4.2", "R22": "V4.2", "R26": "V5.2", "R32": "V5.3",
}

RULE_TO_LEARNING_MODULE = {
    "V1.1": 1,     # 1.1 Opening Call Format -- exact match
    "V1.2": 2,     # 1.2 Station Identification -- Both Parties -- exact match
    "V2.1": None,  # gap: no "QUESTION marker" content in the Learning Module
    "V2.5": None,  # gap: no "REQUEST/ADVISE/INFORMATION" marker content
    "V2.7": None,  # gap: no modal-verb / hedged-phrasing content (see note above)
    "V3.1": 15,    # 3.3 Single-Clause Sentences -- closest available, not exact
    "V4.2": 19,    # 4.3 Slang and Informal Language -- exact match
    "V4.3": 18,    # 4.2 Non-SMCP Abbreviations -- exact match
    "V5.1": 5,     # 1.5 Closing Format ("never combine OVER and OUT") -- exact match
    "V5.2": 25,    # 5.2 SAY AGAIN vs REPEAT -- exact match
    "V5.3": 16,    # 3.4 Spoken Numerals -- Digit-by-Digit -- exact match
}

def render_sidebar():
    with st.sidebar:
        html("""
        <div class="sidebar-logo">
            <div class="sidebar-logo-mark">SMCP</div>
            <div class="sidebar-logo-sub">Compliance Dashboard</div>
        </div>
        """)

        nav_labels = [f"{icon}  {label}" for label, icon in NAV_ITEMS.items()]

        # Handle programmatic navigation from Home cards (must run before widget renders)
        goto = st.session_state.pop("_nav_goto", None)
        if goto and goto in nav_labels:
            # Remove widget key so the index parameter takes effect on this run
            st.session_state.pop("nav_radio", None)
            _nav_idx = nav_labels.index(goto)
        else:
            _nav_idx = 0

        selected   = st.radio("Navigation", nav_labels, index=_nav_idx,
                               label_visibility="collapsed", key="nav_radio")
        st.session_state.active_page = selected.split("  ", 1)[1]

        # ── Current session indicator ─────────────────────────────────────────
        ls = st.session_state.get("loaded_session")
        if ls:
            cr, cr_col = _rate_label(ls["KPI_SUMMARY"]["compliance_rate"])
            html(
                '<div style="margin:16px 0 8px;padding:12px 14px;border-radius:8px;'
                'background:rgba(38,167,223,0.07);border:1px solid rgba(38,167,223,0.2);">'
                '<div style="font-size:0.65rem;font-weight:700;color:#26a7df;'
                'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:6px;">'
                '&#128228; Loaded Session</div>'
                f'<div style="font-size:0.78rem;font-weight:600;color:#e8edf5;margin-bottom:2px;">'
                f'{ls["filename"]}</div>'
                f'<div style="font-size:0.7rem;color:#7a8fa6;">'
                f'{ls["session_id"]} &nbsp;&middot;&nbsp; {ls["analyzed_at"]}</div>'
                f'<div style="font-size:0.82rem;font-weight:700;color:{cr_col};margin-top:6px;">'
                f'Compliance: {cr}</div>'
                '</div>'
            )
            if st.button("✕  Clear Session", key="clear_session_btn",
                         help="Revert to sample data (session stays in history)"):
                st.session_state.loaded_session = None
                st.rerun()
        else:
            html(
                '<div style="margin:16px 0 8px;padding:10px 14px;border-radius:8px;'
                'background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.07);">'
                '<div style="font-size:0.68rem;color:#4a6480;line-height:1.6;">'
                '&#9432; No session loaded.<br>Upload a file to analyse your own data.</div>'
                '</div>'
            )

        # ── Session history (disk-backed, clickable) ──────────────────────────
        history = session_store.load_history()          # always fresh from disk
        st.session_state.session_history = history      # keep state in sync
        if history:
            html(
                '<div style="margin-top:18px;margin-bottom:6px;font-size:0.65rem;'
                'font-weight:700;color:#7a8fa6;text-transform:uppercase;letter-spacing:0.8px;">'
                f'&#128195; Session History ({len(history)} of {session_store.MAX_HISTORY})</div>'
            )
            # enumerate() index is folded into both button keys below as a
            # defence-in-depth measure — belt-and-braces alongside the
            # 2026-08-26 session_id uniqueness fix (see _build_session_data),
            # so a duplicate session_id (e.g. from a session saved before that
            # fix) degrades to two buttons instead of crashing the sidebar.
            for _hist_idx, rec in enumerate(history):    # already newest-first from disk
                rec_cr, rec_col = _rate_label(rec["compliance_rate"])
                is_current = ls and ls["session_id"] == rec["session_id"]
                border_col = "rgba(38,167,223,0.45)" if is_current else "rgba(255,255,255,0.07)"
                bg_col     = "rgba(38,167,223,0.07)"  if is_current else "rgba(255,255,255,0.025)"

                html(
                    f'<div style="padding:8px 10px;border-radius:6px;margin-bottom:4px;'
                    f'background:{bg_col};border:1px solid {border_col};">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                    f'<span style="font-size:0.72rem;color:#c8d6e5;font-weight:600;">'
                    f'{rec["session_id"]}</span>'
                    f'<span style="font-size:0.72rem;font-weight:700;color:{rec_col};">'
                    f'{rec_cr}</span>'
                    f'</div>'
                    f'<div style="font-size:0.65rem;color:#4a6480;margin-top:2px;'
                    f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">'
                    f'{rec["filename"]}</div>'
                    f'<div style="font-size:0.62rem;color:#3a5068;">{rec["analyzed_at"]}</div>'
                    f'</div>'
                )

                btn_col, del_col = st.columns([3, 1])
                with btn_col:
                    btn_label = "✓ Loaded" if is_current else "↩ Load"
                    if st.button(
                        btn_label,
                        key=f"hist_load_{rec['session_id']}_{_hist_idx}",
                        disabled=bool(is_current),
                        use_container_width=True,
                    ):
                        st.session_state.pending_load_id = rec["session_id"]
                        st.rerun()
                with del_col:
                    if st.button(
                        "🗑",
                        key=f"hist_del_{rec['session_id']}_{_hist_idx}",
                        help="Remove this session",
                    ):
                        session_store.delete_session(rec["session_id"])
                        # Clear loaded session if it was this one
                        if ls and ls["session_id"] == rec["session_id"]:
                            st.session_state.loaded_session = None
                        st.session_state.session_history = session_store.load_history()
                        st.rerun()

        # ── Footer ────────────────────────────────────────────────────────────
        html("""
        <div class="sidebar-footer">
            <div class="sidebar-version">v0.1.0-alpha</div><br>
            <div class="sidebar-branding">
                SpaceTime Technologies Oy<br>
                <span style="color:#26a7df;">2026</span>
            </div>
        </div>
        """)

        # ── Visitor counter (below version, above Sign Out) ───────────────────
        try:
            _total   = visitor_tracker.get_total_sessions()
            _today   = visitor_tracker.get_sessions_today()
            _total_s = f"{_total:,}"
            html(
                '<div class="visitor-counter">'
                '<div class="visitor-counter-icon">&#128101;</div>'
                '<div class="visitor-counter-body">'
                f'<div class="visitor-counter-count">{_total_s}</div>'
                '<div class="visitor-counter-label">Total visitors</div>'
                '</div>'
                f'<div class="visitor-counter-new">+{_today} today</div>'
                '</div>'
            )
        except Exception:
            pass   # never let analytics break the sidebar

        html("<br>")
        if st.button("&#8251;  Sign Out", key="sign_out_btn"):
            _do_sign_out()

    return st.session_state.active_page


def _is_mobile_client() -> bool:
    """True when the request came from a phone-sized client.

    2026-08-26. The mobile nav was originally rendered unconditionally and
    hidden on desktop with a CSS media query. That works for a plain marker
    div, but not for the Streamlit WIDGETS that follow it — the selectbox and
    the Session & Account expander are their own DOM blocks, and hiding those
    from CSS means guessing at Streamlit's block nesting with `:has()`
    selectors. That is the same class of internals-guessing that has now
    broken the mobile sidebar twice, so it is not used here.

    Streamlit exposes no viewport width server-side, but it does expose the
    request headers — this app already reads them for visitor tracking — and
    the User-Agent is enough to answer "is this a phone".

    Deliberately fails OPEN: on any error, or a User-Agent we cannot read, we
    return True and render the in-page nav. An extra nav row on a desktop is
    a cosmetic annoyance; a phone with no navigation at all is the bug this
    whole change exists to fix.
    """
    try:
        headers = st.context.headers if hasattr(st, "context") else {}
        ua = (headers.get("User-Agent", "") or "").lower()
    except Exception:
        return True
    if not ua:
        return True
    # iPad reports "Macintosh" in desktop-mode; it has room for the sidebar,
    # so it is intentionally NOT treated as mobile here.
    return any(tok in ua for tok in (
        "iphone", "ipod", "android", "windows phone", "blackberry",
        "opera mini", "mobile safari", "webos",
    ))


def render_mobile_nav(current_page: str):
    """Mobile-only page selector, rendered at the top of the main content area.

    2026-08-26. Why this exists alongside the sidebar: on phones the sidebar
    was unreachable — no drawer, no toggle — because the mobile CSS block used
    `transform: unset` (which computes to `none` for a non-inherited property,
    re-pinning the very lock it meant to release) together with
    `min-width: unset` / `width: auto`, collapsing the panel to zero width.
    That CSS is fixed in styles.css, but it targets Streamlit's INTERNAL
    data-testid names, and requirements.txt pins no Streamlit version — so a
    future Cloud deploy can rename them and strip navigation off mobile again.

    This selector depends only on our own `.mobile-nav-wrap` class and the
    public st.selectbox API, so it cannot break that way. It is rendered
    unconditionally and hidden on desktop by a CSS media query: Streamlit has
    no server-side viewport width, so the show/hide decision must happen in
    the browser, not here.

    Navigation reuses the existing `_nav_goto` mechanism the Home cards
    already use, rather than writing active_page directly — the sidebar radio
    owns that key, and setting it from two widgets in one run makes the two
    fight over which wins.
    """
    if not _is_mobile_client():
        return

    nav_labels = [f"{icon}  {label}" for label, icon in NAV_ITEMS.items()]
    try:
        _idx = list(NAV_ITEMS.keys()).index(current_page)
    except ValueError:
        _idx = 0

    # If the page changed by any route OTHER than this selectbox — the sidebar
    # radio, a Home card, or the post-upload auto-navigate — drop the widget
    # key so the `index` below takes effect. Without this the selectbox still
    # holds its stale value, the mismatch test at the bottom reads it as a
    # fresh user pick, and the two navigation controls bounce the user back
    # and forth in a rerun loop.
    if st.session_state.get("_mobile_nav_last_page") != current_page:
        st.session_state.pop("mobile_nav_select", None)
        st.session_state["_mobile_nav_last_page"] = current_page

    html('<div class="mobile-nav-wrap">'
         '<div class="mobile-nav-label">&#9776; Navigate</div></div>')

    picked = st.selectbox(
        "Navigate", nav_labels, index=_idx,
        key="mobile_nav_select", label_visibility="collapsed",
    )
    picked_page = picked.split("  ", 1)[1]
    if picked_page != current_page:
        st.session_state["_nav_goto"] = picked
        st.session_state["_mobile_nav_last_page"] = picked_page
        st.rerun()

    # ── Session & account controls ────────────────────────────────────────────
    # These live in the sidebar on desktop, and the sidebar is display:none on
    # mobile — so without this panel, a phone user could not load a past
    # session, clear the current one, or sign out at all. Collapsed by default
    # so it costs one line of vertical space until it is needed.
    ls = st.session_state.get("loaded_session")
    with st.expander("⚙️  Session & account", expanded=False):
        if ls:
            _cr, _ = _rate_label(ls["KPI_SUMMARY"]["compliance_rate"])
            st.caption(f'Loaded: **{ls["filename"]}** · {ls["session_id"]} · {_cr}')
            if st.button("✕  Clear Session", key="mobile_clear_session",
                         use_container_width=True):
                st.session_state.loaded_session = None
                st.rerun()
        else:
            st.caption("No session loaded — sample data is shown.")

        history = st.session_state.get("session_history") or []
        if history:
            st.caption("Recent sessions")
            # Same index-suffixed key scheme as the sidebar history: guards
            # against a duplicate session_id from a session stored before the
            # 2026-08-26 uuid fix crashing the page with a duplicate widget key.
            for _i, rec in enumerate(history[:8]):
                _is_cur = bool(ls and ls["session_id"] == rec["session_id"])
                if st.button(
                    f'{"✓" if _is_cur else "↩"}  {rec["session_id"]} · {_rate_label(rec["compliance_rate"])[0]}',
                    key=f'mobile_hist_{rec["session_id"]}_{_i}',
                    disabled=_is_cur,
                    use_container_width=True,
                ):
                    st.session_state.pending_load_id = rec["session_id"]
                    st.rerun()

        if st.button("⎋  Sign Out", key="mobile_sign_out", use_container_width=True):
            _do_sign_out()


# ═════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═════════════════════════════════════════════════════════════════════════════
def _rate_label(rate):
    """(text, colour) for a compliance rate; None means the session escalated."""
    if rate is None:
        return "Escalated", "#e74c3c"
    return f"{rate}%", ("#2ecc71" if rate >= 85 else "#f39c12" if rate >= 70 else "#e74c3c")


def kpi_card(icon, label, value, delta, delta_dir, style_class):
    return (
        f'<div class="kpi-card {style_class}">'
        f'<div class="kpi-icon">{icon}</div>'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-delta {delta_dir}">{delta}</div>'
        f'</div>'
    )

def placeholder_card(title, icon, message):
    return (
        f'<div class="content-card">'
        f'<div class="content-card-title">{title}</div>'
        f'<div class="placeholder-inner">'
        f'<div class="ph-icon">{icon}</div>'
        f'{message}'
        f'</div>'
        f'</div>'
    )


# ═════════════════════════════════════════════════════════════════════════════
# PAGES
# ═════════════════════════════════════════════════════════════════════════════
def page_session_report():
    """Merged Session Overview + Compliance Analysis + Analytics.

    Two-Increment Plan restructuring (2026-07): what used to be 3 separate
    top-level tabs (Session Overview, Compliance Analysis, Analytics) is now
    one "Session Report" page with two sub-views:
      - This Session: single-session detail (KPI tiles, timeline, theme x
        domain heatmap, top gaps, full violation table) -- unchanged content,
        just relocated.
      - Trend: longitudinal view across sessions (compliance trend line +
        one toggleable theme/domain trend chart). The old Operator Scorecard
        ring-metric widget and the separate Violation Frequency bar chart
        were dropped here -- both duplicated data already shown in This
        Session (theme/domain scores, top gaps) without adding new signal;
        a one-line delta caption replaces the ring widget.
    """
    sub = st.tabs(["📊 This Session", "📈 Trend"])

    with sub[0]:
        _render_session_report_this_session()
    with sub[1]:
        _render_session_report_trend()


def _render_session_report_this_session():
    SESSION_META = _get_sd("SESSION_META")
    UTTERANCES   = _get_sd("UTTERANCES")
    HEATMAP_DATA = _get_sd("HEATMAP_DATA")
    VIOLATIONS   = _get_sd("VIOLATIONS")
    k = _get_sd("KPI_SUMMARY")

    html(f"""<div class="page-section-header">
        <div class="section-heading">&#128202; This Session</div>
        <div class="section-subtext">
            Real-time compliance summary &mdash;
            {SESSION_META['scenario']} &bull; {SESSION_META['vessel_name']} &bull;
            {SESSION_META['date']}
        </div></div>""")

    # 2026-08-24: sessions saved BEFORE the check-level metric existed have no
    # checks_run in their stored payload, and their `compliance_rate` still holds
    # the old all-or-nothing value. Loading one from history would otherwise show
    # that 0-ish number under the heading "Compliance Rate" — exactly the silent
    # misreading the new metric was introduced to stop. Detect and label it.
    # (Confirmed in real use 2026-08-25: a session loaded from the previous day's
    # history hit this branch and correctly announced itself instead of quietly
    # reporting 0.0% as though it were the graded rate.)
    # NB: on a legacy session this card must NOT fall back to showing the
    # clean-turn figure — the next card already shows exactly that, and two
    # cards restating one number in different units is its own kind of
    # misleading. The check-level rate genuinely does not exist for these
    # sessions, so say so and show no number at all.
    _is_legacy = not k.get("checks_run")
    _escalated = k.get("scoring_status") == "escalated"
    _alerts    = (st.session_state.get("loaded_session") or {}).get("ALERTS", [])
    if _escalated:
        import html as _html
        _items = "".join(
            '<div style="padding:10px 0;border-top:1px solid rgba(231,76,60,0.25);">'
            f'<b style="color:#e8edf5;">{_html.escape(a["aspect"])} ({a["aspect_id"]})</b>'
            f'<span style="color:#94a3b8;"> &middot; {_html.escape(a["speaker"])}'
            f' &middot; {_html.escape(a["time"] or "Turn " + str(a["utterance_id"]))}</span>'
            f'<div style="color:#c8d6e5;margin-top:4px;">&ldquo;{_html.escape(a["utterance"])}&rdquo;</div>'
            '</div>' for a in _alerts)
        html('<div class="content-card" style="border-left:4px solid #e74c3c;">'
             '<div style="font-size:1rem;font-weight:700;color:#e74c3c;margin-bottom:6px;">'
             '&#128680; Escalated to the instructor: this session was not scored</div>'
             '<div style="font-size:0.85rem;color:#94a3b8;margin-bottom:10px;">'
             'A critical communication error was found, so no compliance rate is given. '
             'Review the transmission below first.</div>'
             + _items + '</div>')

    kpis = "".join([
        kpi_card("🎯", "Compliance Rate",
                 "—" if _is_legacy or _escalated else f"{k['compliance_rate']}%",
                 ("not recorded for this session — re-analyse to compute"
                  if _is_legacy else "not scored: escalated" if _escalated
                  else k["compliance_delta"]),
                 "neutral" if _is_legacy or _escalated else k["compliance_dir"], "accent"),
        kpi_card("✅", "Clean Turns",
                 k.get("clean_turns", "—"),
                 k.get("clean_turns_delta", "turns with no deviation"),
                 k.get("clean_turns_dir", "down"), "navy"),
        kpi_card("🚨", "Critical Violations",
                 str(k["critical_violations"]),
                 k["critical_delta"], k["critical_dir"], "critical"),
        kpi_card("⚠️", "High Violations",
                 str(k["high_violations"]),
                 k["high_delta"], k["high_dir"], "warning"),
        kpi_card("ℹ️", "Advisory Violations",
                 str(k["advisory_violations"]),
                 k["advisory_delta"], k["advisory_dir"], "navy"),
        kpi_card("🌐", "IALA Domains Affected",
                 k["domains_affected"],
                 k["domains_delta"], k["domains_dir"], "success"),
    ])
    html(f'<div class="kpi-grid">{kpis}</div>')

    _engine = (st.session_state.get("loaded_session") or {}).get("ENGINE") or {}
    if _engine.get("not_evaluable"):
        with st.expander(f'What was not evaluated ({len(_engine["not_evaluable"])} aspects'
                         + (f', {k["checks_errored"]} failed checks' if k.get("checks_errored") else "")
                         + ')'):
            st.caption("These are left out of every rate. They count neither as passed nor as failed.")
            for _aid, _why in _engine["not_evaluable"].items():
                st.markdown(f"- **{_aid}** {_why}")
            if _engine.get("trial_findings"):
                st.markdown("**On trial: possible findings, not scored**")
                st.dataframe(pd.DataFrame([
                    {"Aspect": f'{t["aspect"]} ({t["aspect_id"]})', "Speaker": t["speaker"],
                     "Time": t["time"] or f'Turn {t["utterance_id"]}', "What was said": t["utterance"]}
                    for t in _engine["trial_findings"]]), hide_index=True, use_container_width=True)
            st.caption(f'{_engine["name"]} {_engine["version"]} · '
                       f'critical list: {_engine["critical_policy"]}')

    html('<div class="content-card"><div class="content-card-title">Session Timeline</div>')
    # "Context" = a turn excluded from scoring by the speaker filter. It needs
    # its own muted tier: rendering it as OK/green would read as a turn that
    # passed every rule, when in fact no rule was ever applied to it.
    _risk_color = {"Critical": "#e74c3c", "High": "#f39c12",
                   "Advisory": "#26a7df", "OK": "#2ecc71",
                   "Context": "#5a6b7f"}
    timeline_rows = []
    for utt in UTTERANCES:
        if not utt.get("scored", True):
            risk, label = "Context", "–"
        else:
            risk  = utt["violations"][0]["risk"] if utt["violations"] else "OK"
            label = utt["violations"][0]["variable_id"] if utt["violations"] else "✓"
        timeline_rows.append({
            "time":    utt["time"],
            "speaker": utt["speaker"],
            "risk":    risk,
            "color":   _risk_color[risk],
            "label":   label,
            "excerpt": utt["text"][:60] + ("…" if len(utt["text"]) > 60 else ""),
        })
    df_tl = pd.DataFrame(timeline_rows)
    # Chronological category order for the x-axis, deduped but order-preserving
    # (see the xaxis comment below for why this is needed).
    _tl_order = list(dict.fromkeys(r["time"] for r in timeline_rows))
    fig_tl = go.Figure()
    for risk_tier, color in _risk_color.items():
        sub_tl = df_tl[df_tl["risk"] == risk_tier]
        if sub_tl.empty:
            continue
        fig_tl.add_trace(go.Scatter(
            x=sub_tl["time"],
            y=sub_tl["speaker"],
            mode="markers+text",
            marker=dict(size=14, color=color,
                        line=dict(width=1.5, color="rgba(255,255,255,0.3)")),
            text=sub_tl["label"],
            textposition="top center",
            textfont=dict(size=9, color="#e8edf5"),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "%{customdata[1]}<br>"
                "Risk: " + risk_tier + "<extra></extra>"
            ),
            customdata=sub_tl[["time", "excerpt"]].values,
            name=risk_tier,
        ))
    fig_tl.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.03)",
        font=dict(color="#e8edf5", family="Hedvig Letters Sans"),
        height=220,
        margin=dict(l=10, r=10, t=10, b=10),
        # 2026-08-24 BUG FIX: the x values are timestamp STRINGS, so plotly
        # treats the axis as categorical and builds category order from the
        # order values are first seen — and because traces are added grouped by
        # risk tier (Critical, then High, then Advisory, then OK), a turn whose
        # top violation was High landed after every Critical turn regardless of
        # when it actually occurred. On EX003.txt that put 00:00:02 to the right
        # of 00:00:06. Pinning categoryarray to the real utterance order fixes
        # it; UTTERANCES is already chronological because analyse_utterances()
        # sorts by timestamp whenever every timestamp parses.
        xaxis=dict(showgrid=False, color="#4a6480",
                   title="", tickfont=dict(size=10),
                   type="category", categoryorder="array",
                   categoryarray=_tl_order),
        yaxis=dict(showgrid=False, color="#4a6480",
                   title="", tickfont=dict(size=11)),
        legend=dict(orientation="h", y=-0.25, font=dict(size=10),
                    bgcolor="rgba(0,0,0,0)"),
        showlegend=True,
    )
    st.plotly_chart(fig_tl, use_container_width=True, config={"displayModeBar": False})
    html("</div>")

    # Note: the old standalone "IALA V-103 Domain Compliance" bar chart that
    # lived here was dropped -- its domain axis is already covered (in more
    # detail, cross-referenced against theme) by the heatmap immediately
    # below, so keeping both was showing the same domain scores twice.

    # 2026-07: dropped the "Top Compliance Gaps" ranked-list widget that used
    # to sit next to this heatmap in a 2:1 column split. It duplicated
    # information already shown twice over -- the same variable_id/risk/count
    # data is in the Violation Detail Table immediately below (row-level) and
    # the same theme x domain compliance pattern is already in this heatmap
    # (aggregate-level) -- without adding a new axis of information, so it was
    # flagged as the one genuinely redundant visualization on this page
    # (HANDOVER.md 2026-07-11, item 4). The heatmap now runs full width.
    html('<div class="content-card"><div class="content-card-title">Compliance Heatmap &mdash; Theme &times; IALA Domain</div>')
    hm = HEATMAP_DATA
    import numpy as np
    matrix_np = np.array(
        [[v if v is not None else float("nan") for v in row]
         for row in hm["matrix"]],
        dtype=float,
    )
    # 2026-07: recoloured to the SAME discrete red/amber/green traffic-light
    # bands used for compliance-rate badges elsewhere in the dashboard
    # (see the cr_col / rec_col thresholds: <70% red, 70-85% amber, >=85%
    # green -- e.g. lines using "#2ecc71" if cr >= 85 else "#f39c12" if
    # cr >= 70 else "#e74c3c"). Previously this heatmap used its own
    # independent 4-stop smooth gradient with different breakpoints, so a
    # cell could look "amber" here while the identical percentage would
    # render as "green" on the Home scorecard -- inconsistent at a glance.
    # Paired [t,t] stops below create hard steps instead of a gradient.
    _hm_lo, _hm_hi = 50, 100
    _hm_t70 = (70 - _hm_lo) / (_hm_hi - _hm_lo)
    _hm_t85 = (85 - _hm_lo) / (_hm_hi - _hm_lo)
    fig_hm = go.Figure(go.Heatmap(
        z=matrix_np,
        x=hm["domains"],
        y=hm["themes"],
        colorscale=[
            [0.0,        "#e74c3c"],
            [_hm_t70,    "#e74c3c"],
            [_hm_t70,    "#f39c12"],
            [_hm_t85,    "#f39c12"],
            [_hm_t85,    "#2ecc71"],
            [1.0,        "#2ecc71"],
        ],
        zmin=_hm_lo, zmax=_hm_hi,
        text=[[f"{v:.0f}%" if not (v != v) else "—"
               for v in row] for row in matrix_np],
        texttemplate="%{text}",
        textfont=dict(size=11, color="#ffffff"),
        hovertemplate="<b>%{y}</b><br>%{x}<br>Compliance: %{z:.1f}%<extra></extra>",
        showscale=True,
        colorbar=dict(
            title=dict(text="Compliance %", font=dict(color="#b0c4d8", size=11)),
            tickfont=dict(color="#b0c4d8", size=10),
            bgcolor="rgba(0,0,0,0)",
            outlinecolor="rgba(0,0,0,0)",
        ),
    ))
    fig_hm.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e8edf5", family="Hedvig Letters Sans"),
        height=320,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(tickfont=dict(size=10), color="#b0c4d8"),
        yaxis=dict(tickfont=dict(size=10), color="#b0c4d8", autorange="reversed"),
    )
    st.plotly_chart(fig_hm, use_container_width=True, config={"displayModeBar": False})
    html("</div>")

    html('<div class="content-card"><div class="content-card-title">Violation Detail Table</div>')
    # 2026-08-25: previously built from the flat VIOLATIONS list, so a turn
    # with zero violations never produced a row — the table showed only what
    # went wrong, with no way to see it against the turns that were fine.
    # Now built from UTTERANCES (one row per turn, always) so compliant turns
    # are visible alongside violations, not just implied by their absence.
    _risk_badge = {
        "Critical": "🔴 Critical",
        "High":     "🟠 High",
        "Advisory": "🔵 Advisory",
    }
    _risk_order = {"Critical": 0, "High": 1, "Advisory": 2}

    def _status_badge(u):
        if not u.get("scored", True):
            return "⚪ Context"           # excluded by the speaker filter — never scored
        if not u["violations"]:
            return "✅ Compliant"
        worst = min(u["violations"], key=lambda v: _risk_order.get(v["risk"], 99))
        return _risk_badge.get(worst["risk"], worst["risk"])

    _view = st.radio(
        "Show",
        ["All utterances", "Violations only", "Compliant only"],
        index=0, horizontal=True, key="violation_table_filter",
        label_visibility="collapsed",
    )
    if _view == "Violations only":
        _rows_src = [u for u in UTTERANCES if u.get("scored", True) and u["violations"]]
    elif _view == "Compliant only":
        _rows_src = [u for u in UTTERANCES if u.get("scored", True) and not u["violations"]]
    else:
        _rows_src = UTTERANCES

    df_viol = pd.DataFrame([
        {
            "Time":        u["time"],
            "Speaker":     u["speaker"],
            "Utterance":   u["text"],
            "Status":      _status_badge(u),
            "Variable":    ", ".join(v["variable_id"] for v in u["violations"]) or "—",
            "Issue":       "; ".join(v["description"] for v in u["violations"])
                           or ("Not scored (excluded by speaker filter)"
                               if not u.get("scored", True) else "No deviation detected"),
            "Expected SMCP phrase": "; ".join(
                v.get("expected", "") for v in u["violations"] if v.get("expected")
            ) or "—",
        }
        for u in _rows_src
    ])
    st.dataframe(
        df_viol,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Status":    st.column_config.TextColumn("Status",    width="small"),
            "Variable":  st.column_config.TextColumn("Var.",      width="small"),
            "Utterance": st.column_config.TextColumn("Utterance", width="large"),
            "Issue":     st.column_config.TextColumn("Issue",     width="large"),
            "Expected SMCP phrase": st.column_config.TextColumn(
                "Expected SMCP phrase", width="large"),
        },
    )
    html("</div>")


def _operator_trend(loaded):
    """This operator's stored sessions, oldest first, as three trend lists.

    Only sessions scored by the same engine version and critical list are used:
    a line across two rule sets would show the software changing, not the person."""
    same = lambda p: (p.get("ENGINE", {}).get("version"), p.get("ENGINE", {}).get("critical_policy"),
                      p.get("ENGINE", {}).get("over_expected"))
    sessions = [p for p in session_store.load_operator_sessions(loaded["SESSION_META"]["operator"])
                if same(p) == same(loaded)]
    if not any(p["session_id"] == loaded["session_id"] for p in sessions):
        sessions.append(loaded)
    return tuple([p[key][-1] for p in sessions]
                 for key in ("SESSION_TREND", "THEME_TREND", "DOMAIN_TREND"))


def _render_session_report_trend():
    """Longitudinal sub-view of Session Report.

    Trimmed from the old Analytics page: dropped the Operator Scorecard
    ring-metric widget (its numbers are the same theme/domain scores already
    shown in This Session, just redrawn as rings, plus a delta already
    restated below as a one-line caption) and the Violation Frequency bar
    chart (same data as This Session's ranked-gaps list, since removed
    2026-07 -- see _render_session_report_this_session). What's
    left is the two things that only exist here -- trend over time, not a
    single-session snapshot: the compliance trend line, and one theme/domain
    trend chart the user can toggle between instead of viewing both a radar
    and a grouped bar chart back to back.
    """
    loaded = st.session_state.get("loaded_session")
    if loaded:
        SESSION_TREND, THEME_TREND, DOMAIN_TREND = _operator_trend(loaded)
        operator = loaded["SESSION_META"]["operator"]
    else:
        SESSION_TREND = _SAMPLE_SESSION_TREND
        THEME_TREND   = _SAMPLE_THEME_TREND
        DOMAIN_TREND  = _SAMPLE_DOMAIN_TREND
        operator      = _SAMPLE_SCORECARD["operator"]

    html("""<div class="page-section-header">
        <div class="section-heading">&#128200; Trend</div>
        <div class="section-subtext">Longitudinal compliance trend across sessions for this operator.</div>
    </div>""")
    if not loaded:
        st.info("Demo data. Load or upload a session to see a real operator's trend.")

    with st.container():
        st.markdown('<div class="page-container">', unsafe_allow_html=True)

        # Escalated sessions carry no rate, so the change is measured between
        # the two most recent SCORED ones.
        rates     = [e["compliance"] for e in SESSION_TREND if e["compliance"] is not None]
        escalated = len(SESSION_TREND) - len(rates)
        current   = SESSION_TREND[-1]["compliance"]
        if current is None:
            headline, change = "Escalated", "latest session was not scored"
            trend_color = "#e74c3c"
        else:
            headline = f"{current:.1f}%"
            if len(rates) > 1:
                delta = rates[-1] - rates[-2]
                change = f'{"▲ +" if delta >= 0 else "▼ "}{delta:.1f} points vs previous scored session'
                trend_color = "#2ecc71" if delta >= 0 else "#e74c3c"
            else:
                change, trend_color = "first scored session, nothing to compare yet", "#7a8fa6"

        html(
            f'<div class="content-card" style="margin:0 36px 20px;">'
            f'<div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">{operator}</div>'
            f'<div style="display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;">'
            f'<div style="font-size:2.4rem;font-weight:800;color:#ffffff;line-height:1;">{headline}</div>'
            f'<div style="font-size:0.85rem;color:{trend_color};">{change}</div>'
            f'</div>'
            f'<div style="font-size:0.75rem;color:#4a6480;margin-top:4px;">'
            f'{len(SESSION_TREND)} session{"s" if len(SESSION_TREND) != 1 else ""} under this engine version'
            + (f' &nbsp;&middot;&nbsp; {escalated} escalated' if escalated else '') +
            '</div></div>'
        )

        df_trend = pd.DataFrame(SESSION_TREND)
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            # Two sessions on one day are two points, so the axis is per session.
            x=[f'{d}<br>{n}' for d, n in zip(df_trend["date"], df_trend["session"])],
            y=df_trend["compliance"],
            mode="lines+markers",
            line=dict(color="#26a7df", width=2.5),
            marker=dict(size=8, color="#26a7df",
                        line=dict(color="#0a1628", width=2)),
            fill="tozeroy",
            fillcolor="rgba(38,167,223,0.08)",
            name="Compliance %",
            hovertemplate="<b>%{x}</b><br>Compliance: %{y:.1f}%<extra></extra>",
        ))
        fig_trend.add_hline(
            y=85, line_dash="dot",
            line_color="rgba(46,204,113,0.5)", line_width=1.5,
            annotation_text="Target 85%",
            annotation_font_color="#2ecc71",
            annotation_font_size=10,
        )
        fig_trend.update_layout(
            title=dict(text="Compliance Trend — Session History",
                       font=dict(size=13, color="#94a3b8"), x=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Hedvig Letters Sans, sans-serif", color="#94a3b8"),
            margin=dict(t=40, b=30, l=0, r=10),
            xaxis=dict(showgrid=False, color="#4a6480", tickfont=dict(size=10)),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)",
                       color="#4a6480", ticksuffix="%",
                       range=[40, 105], tickfont=dict(size=10)),
            height=300,
            showlegend=False,
        )
        st.plotly_chart(fig_trend, use_container_width=True,
                        config={"displayModeBar": False})

        view_by = st.radio(
            "View trend by", ["Theme", "Domain"],
            horizontal=True, key="trend_view_by",
        )

        if view_by == "Theme":
            # Only sessions that were scored have theme scores to draw.
            drawn = [e for e in THEME_TREND
                     if any(v is not None for k, v in e.items() if k != "session")][-2:]
            if not drawn:
                st.info("No scored session to compare by theme yet.")
            styles = [("Previous", "rgba(243,156,18,0.10)", "#f39c12", 1.5, "dot"),
                      ("Latest scored", "rgba(38,167,223,0.15)", "#26a7df", 2, "solid")]
            fig_radar = go.Figure()
            for entry, (label, fill, color, width, dash) in zip(drawn, styles[-len(drawn):] if drawn else []):
                axes = [(t, v) for t, v in entry.items() if t != "session" and v is not None]
                axes.append(axes[0])
                fig_radar.add_trace(go.Scatterpolar(
                    r=[v for _, v in axes], theta=[t for t, _ in axes],
                    fill="toself", fillcolor=fill,
                    line=dict(color=color, width=width, dash=dash),
                    name=f"{label} ({entry['session']})",
                ))
            fig_radar.update_layout(
                title=dict(text="SMCP Theme Radar — Current vs Previous",
                           font=dict(size=13, color="#94a3b8"), x=0),
                polar=dict(
                    bgcolor="rgba(0,0,0,0)",
                    radialaxis=dict(
                        visible=True, range=[0, 100],
                        ticksuffix="%", tickfont=dict(size=9),
                        gridcolor="rgba(255,255,255,0.08)",
                        linecolor="rgba(255,255,255,0.08)",
                    ),
                    angularaxis=dict(
                        tickfont=dict(size=9, color="#94a3b8"),
                        linecolor="rgba(255,255,255,0.1)",
                    ),
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Hedvig Letters Sans, sans-serif", color="#94a3b8"),
                margin=dict(t=40, b=30, l=20, r=20),
                height=420,
                legend=dict(
                    font=dict(size=10), bgcolor="rgba(0,0,0,0)",
                    orientation="h", yanchor="bottom", y=-0.15,
                    x=0.5, xanchor="center",
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_radar, use_container_width=True,
                            config={"displayModeBar": False})
        else:
            df_dt = pd.DataFrame(DOMAIN_TREND)
            domains = [
                "Traffic Organisation", "Navigational Assistance",
                "Port Operations", "Emergency Response",
                "Coordinated SAR Operations",
            ]
            dom_colors  = ["#26a7df", "#2ecc71", "#f39c12", "#e74c3c", "#9b59b6"]
            dom_shorts  = ["Traffic Org.", "Nav. Assist.", "Port Ops.",
                           "Emergency", "SAR Ops."]

            fig_dom = go.Figure()
            for domain, color, short in zip(domains, dom_colors, dom_shorts):
                if domain in df_dt.columns:
                    fig_dom.add_trace(go.Bar(
                        name=short,
                        x=df_dt["session"],
                        y=df_dt[domain],
                        marker_color=color,
                        opacity=0.85,
                        hovertemplate=(
                            f"<b>{domain}</b><br>"
                            "Session: %{x}<br>Score: %{y:.1f}%<extra></extra>"
                        ),
                    ))
            fig_dom.update_layout(
                title=dict(text="IALA Domain Scores — Session Trend",
                           font=dict(size=13, color="#94a3b8"), x=0),
                barmode="group",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Hedvig Letters Sans, sans-serif", color="#94a3b8"),
                margin=dict(t=40, b=70, l=0, r=10),
                xaxis=dict(showgrid=False, color="#4a6480", tickfont=dict(size=9)),
                yaxis=dict(
                    showgrid=True, gridcolor="rgba(255,255,255,0.05)",
                    color="#4a6480", ticksuffix="%",
                    range=[0, 115], tickfont=dict(size=9),
                ),
                height=420,
                legend=dict(
                    font=dict(size=9), bgcolor="rgba(0,0,0,0)",
                    orientation="h", yanchor="bottom", y=-0.22,
                    x=0.5, xanchor="center",
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_dom, use_container_width=True,
                            config={"displayModeBar": False})

        st.markdown('</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — TRAINING & PRACTICE
# ═════════════════════════════════════════════════════════════════════════════

_TP_TABS = ["📋 Training Plan", "📚 Learning Module", "🎙️ Practice Mode"]


def page_training_practice():
    """Merged Training Recommendations + Learning Module + Practice Mode.

    Two-Increment Plan restructuring (2026-07): these three used to be
    separate top-level tabs even though they're one pipeline -- a flagged
    gap, the reference material for it, and a place to drill it live.
    Training Recommendations already linked each gap to a specific Learning
    Module section (RULE_TO_LEARNING_MODULE); this just makes that the
    default path instead of a detour through the sidebar, while keeping
    free-form browsing of the full library and the full scenario list as
    explicit entry points (not every study session starts from a flagged
    violation).

    Local sub-navigation uses the same radio + one-shot override pattern as
    the sidebar's own nav_radio (Streamlit's st.tabs() has no supported way
    to switch tabs programmatically, which "Practice this" / "Open in
    Learning Module" need to do), scoped to this page via `_tp_goto` /
    `tp_subview_radio` instead of the sidebar's `_nav_goto` / `nav_radio`.
    """
    html('<div class="page-section-header">'
         '<div class="section-heading">&#127891; Training &amp; Practice</div>'
         '<div class="section-subtext">Personalised remediation plan, reference material, and live practice — all in one place.</div>'
         '</div>')
    st.markdown('<div class="page-container">', unsafe_allow_html=True)

    _tp_goto = st.session_state.pop("_tp_goto", None)
    if _tp_goto in _TP_TABS:
        st.session_state.pop("tp_subview_radio", None)
        _tp_idx = _TP_TABS.index(_tp_goto)
    else:
        _tp_idx = 0
    sub = st.radio("Training & Practice sub-navigation", _TP_TABS, index=_tp_idx,
                   horizontal=True, label_visibility="collapsed", key="tp_subview_radio")
    html('<div style="height:14px;"></div>')

    if sub == _TP_TABS[0]:
        _render_training_plan()
    elif sub == _TP_TABS[1]:
        _render_learning_module_body()
    else:
        _render_practice_body()

    st.markdown('</div>', unsafe_allow_html=True)


def _render_training_plan():
    TRAINING_PLAN = _get_sd("TRAINING_PLAN")
    SESSION_META  = _get_sd("SESSION_META")
    KPI_SUMMARY   = _get_sd("KPI_SUMMARY")

    if True:
        total_mins     = sum(e["est_minutes"] for e in TRAINING_PLAN)
        critical_count = sum(1 for e in TRAINING_PLAN if e["risk"] == "Critical")
        high_count     = sum(1 for e in TRAINING_PLAN if e["risk"] == "High")
        advisory_count = sum(1 for e in TRAINING_PLAN if e["risk"] == "Advisory")
        total_violations = (KPI_SUMMARY["critical_violations"]
                            + KPI_SUMMARY["high_violations"]
                            + KPI_SUMMARY["advisory_violations"])

        html(
            '<div class="content-card" style="margin:0 36px 24px;">' +
            '<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:20px;">' +
            '<div>' +
            '<div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Recommended Study Plan</div>' +
            f'<div style="font-size:1.1rem;font-weight:700;color:#ffffff;">{SESSION_META["operator"]} &nbsp;&middot;&nbsp; Session {SESSION_META["session_id"]}</div>' +
            f'<div style="font-size:0.78rem;color:#4a6480;margin-top:4px;">Based on {total_violations} violations detected &nbsp;&middot;&nbsp; {len(TRAINING_PLAN)} remediation items</div>' +
            '</div>' +
            '<div style="display:flex;gap:24px;flex-wrap:wrap;">' +
            f'<div style="text-align:center;"><div style="font-size:1.8rem;font-weight:800;color:#ffffff;">{total_mins}</div><div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;">Est. Minutes</div></div>' +
            f'<div style="text-align:center;"><div style="font-size:1.8rem;font-weight:800;color:#e74c3c;">{critical_count}</div><div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;">Critical</div></div>' +
            f'<div style="text-align:center;"><div style="font-size:1.8rem;font-weight:800;color:#f39c12;">{high_count}</div><div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;">High</div></div>' +
            f'<div style="text-align:center;"><div style="font-size:1.8rem;font-weight:800;color:#26a7df;">{advisory_count}</div><div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;">Advisory</div></div>' +
            '</div></div></div>'
        )

        risk_order  = {"Critical": 0, "High": 1, "Advisory": 2}
        risk_colors = {"Critical": "#e74c3c", "High": "#f39c12", "Advisory": "#26a7df"}
        risk_bg     = {
            "Critical": "rgba(231,76,60,0.06)",
            "High":     "rgba(243,156,18,0.06)",
            "Advisory": "rgba(38,167,223,0.06)",
        }
        risk_icons  = {"Critical": "&#128721;", "High": "&#9888;&#65039;", "Advisory": "&#8505;&#65039;"}

        sorted_plan  = sorted(TRAINING_PLAN, key=lambda x: (risk_order.get(x["risk"], 3), x["priority"]))
        current_tier = None

        for entry in sorted_plan:
            tier = entry["risk"]
            col  = risk_colors[tier]
            bg   = risk_bg[tier]

            if tier != current_tier:
                current_tier = tier
                html(
                    f'<div style="font-size:0.8rem;font-weight:700;color:{col};' +
                    'text-transform:uppercase;letter-spacing:1px;' +
                    f'margin:20px 36px 8px;display:flex;align-items:center;gap:8px;">' +
                    f'{risk_icons[tier]} {tier} Priority</div>'
                )

            html(
                f'<div style="margin:0 36px 10px;padding:18px 20px;border-radius:10px;' +
                f'background:{bg};border:1px solid {col}33;border-left:4px solid {col};">' +
                '<div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:12px;">' +
                '<div style="flex:1;min-width:200px;">' +
                '<div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">' +
                f'<span style="font-size:0.7rem;font-weight:700;color:{col};background:{col}22;' +
                f'padding:2px 8px;border-radius:4px;letter-spacing:0.5px;">{entry["variable_id"]}</span>' +
                f'<span style="font-size:0.92rem;font-weight:600;color:#ffffff;">{entry["label"]}</span>' +
                '</div>' +
                f'<div style="font-size:0.8rem;color:#7a8fa6;margin-bottom:4px;">&#128218; {entry["module"]} &nbsp;&middot;&nbsp; {entry["section"]}</div>' +
                f'<div style="font-size:0.85rem;color:#c8d6e5;line-height:1.6;margin-top:8px;">&#127919; {entry["action"]}</div>' +
                '</div>' +
                f'<div style="text-align:center;min-width:80px;">' +
                f'<div style="font-size:1.5rem;font-weight:700;color:#ffffff;">{entry["est_minutes"]}</div>' +
                '<div style="font-size:0.68rem;color:#7a8fa6;text-transform:uppercase;">min</div>' +
                '</div></div></div>'
            )

            lm_id = RULE_TO_LEARNING_MODULE.get(
                GRAPH_TO_RULE.get(entry["variable_id"], entry["variable_id"]))
            btn_col1, btn_col2, _spacer = st.columns([0.28, 0.28, 0.44])
            with btn_col1:
                if lm_id is not None:
                    if st.button(
                        "📖  View reference →",
                        key=f"lm_open_{entry['variable_id']}_{entry['priority']}",
                        use_container_width=True,
                    ):
                        st.session_state["lm_deeplink"] = lm_id
                        st.session_state["_tp_goto"] = _TP_TABS[1]
                        st.rerun()
                else:
                    html(
                        '<div style="font-size:0.72rem;color:#94a3b8;padding:4px 2px 12px;">'
                        '&#9888;&#65039; No matching Learning Module content yet for '
                        f'{entry["variable_id"]} &mdash; flagged as a content gap.</div>'
                    )
            with btn_col2:
                if st.button(
                    "🎙️  Practice this →",
                    key=f"prac_open_{entry['variable_id']}_{entry['priority']}",
                    use_container_width=True,
                ):
                    st.session_state["prac_suggested_variable"] = entry["variable_id"]
                    for _k in ["prac_state", "prac_scenario", "prac_role",
                               "prac_step", "prac_history", "prac_user_steps"]:
                        st.session_state.pop(_k, None)
                    st.session_state["_tp_goto"] = _TP_TABS[2]
                    st.rerun()

        html('<div style="margin:28px 36px 8px;">' +
             '<div style="font-size:0.8rem;font-weight:700;color:#94a3b8;text-transform:uppercase;' +
             'letter-spacing:1px;margin-bottom:10px;">&#9997;&#65039; Instructor Notes</div></div>')

        notes = st.text_area(
            label="Instructor notes",
            placeholder="e.g. Focus on Module 2 marker drills before next session. Schedule 1:1 debrief on V1.1 message format.",
            height=100,
            label_visibility="collapsed",
        )
        if notes:
            html(
                '<div style="margin:8px 36px 0;padding:12px 16px;border-radius:8px;' +
                'background:rgba(38,167,223,0.08);border:1px solid rgba(38,167,223,0.25);' +
                f'font-size:0.85rem;color:#c8d6e5;">&#128204; Saved: {notes}</div>'
            )

        html('<div style="margin:28px 36px 8px;">' +
             '<div style="font-size:0.8rem;font-weight:700;color:#94a3b8;text-transform:uppercase;' +
             'letter-spacing:1px;margin-bottom:10px;">&#128218; Open-ended study</div>' +
             '<div style="font-size:0.78rem;color:#7a8fa6;margin-bottom:12px;">' +
             'Not tied to a specific flagged gap? Browse everything directly.</div></div>')
        browse_col1, browse_col2, _spacer2 = st.columns([0.28, 0.28, 0.44])
        with browse_col1:
            if st.button("📚  Browse full Learning Module", key="tp_browse_lm",
                         use_container_width=True):
                st.session_state["_tp_goto"] = _TP_TABS[1]
                st.rerun()
        with browse_col2:
            if st.button("🎙️  Browse all Practice scenarios", key="tp_browse_practice",
                         use_container_width=True):
                st.session_state.pop("prac_suggested_variable", None)
                for _k in ["prac_state", "prac_scenario", "prac_role",
                           "prac_step", "prac_history", "prac_user_steps"]:
                    st.session_state.pop(_k, None)
                st.session_state["_tp_goto"] = _TP_TABS[2]
                st.rerun()


def _render_learning_module_body():
    """Embeds research/SMCP_Learning_Module.html full-screen inside the dashboard.

    Reuses the same components.html() embedding pattern as Home's Function
    Scope Map (see page_home). Supports deep-linking: if
    st.session_state["lm_deeplink"] is set (an int VARS id from
    RULE_TO_LEARNING_MODULE), a small script is injected before the file's
    closing </body> so the embedded page jumps straight to that Phrase
    Library card on load. The flag is popped (one-shot) so navigating away
    and back doesn't keep re-triggering the same deep link.
    """
    import os
    import streamlit.components.v1 as components

    lm_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'research', 'SMCP_Learning_Module.html')
    )

    html(
        '<div style="margin:0 0 14px;font-size:0.8rem;color:#7a8fa6;">'
        'Full SMCP phrase library, lessons, scenario practice, and quiz &mdash; '
        'Maritime VHF Communication Training.</div>'
    )

    deeplink = st.session_state.pop("lm_deeplink", None)

    if os.path.exists(lm_path):
        with open(lm_path, 'r', encoding='utf-8') as fh:
            lm_html = fh.read()
        if deeplink is not None:
            inject = f'<script>window.SMCP_DEEPLINK_TARGET = {int(deeplink)};</script>'
            if '</body>' in lm_html:
                lm_html = lm_html.replace('</body>', inject + '</body>')
            else:
                lm_html += inject
        components.html(lm_html, height=1000, scrolling=True)
    else:
        html(
            '<div style="padding:14px 18px;border-radius:8px;'
            'background:rgba(231,76,60,0.08);border:1px solid rgba(231,76,60,0.25);'
            'font-size:0.78rem;color:#e74c3c;">'
            f'&#9888; Learning Module file not found at:<br><code>{lm_path}</code></div>'
        )


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — HOME
# ═════════════════════════════════════════════════════════════════════════════

def page_home():
    import os
    import streamlit.components.v1 as components

    fn_map_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'OUTPUTS', 'SMCP_Dashboard_Functions.html')
    )

    html(
        '<div class="page-section-header">'
        '<div class="section-heading">&#127968; SMCP Compliance Dashboard</div>'
        '<div class="section-subtext">'
        'Maritime VHF Communication Analysis System'
        '</div>'
        '</div>'
    )
    st.markdown('<div class="page-container">', unsafe_allow_html=True)

    # ── Intro ──────────────────────────────────────────────────────────────────
    html("""
    <div style="background:rgba(38,167,223,0.07);border:1px solid rgba(38,167,223,0.20);
    border-radius:10px;padding:18px 24px;margin-bottom:24px;line-height:1.7;">
      <div style="font-size:0.95rem;font-weight:700;color:#26a7df;margin-bottom:6px;">
        Welcome to the SMCP Compliance Dashboard
      </div>
      <div style="font-size:0.82rem;color:#c8d6e5;">
        Upload maritime VHF transcripts and analyse them against
        <strong style="color:#fff;">IMO Standard Marine Communication Phrases (SMCP)</strong>.
        The system detects violations across 11 rule categories, scores compliance by domain
        and theme, and generates a personalised training plan you can act on immediately
        under <b>Training &amp; Practice</b>.
      </div>
      <div style="font-size:0.78rem;color:#7a8fa6;margin-top:10px;line-height:1.7;">
        The map below shows every function this system covers, grouped into 7 scope layers
        &mdash; from transcript ingestion through risk scoring, visualisation, analytics,
        training recommendations, and user management.
      </div>
      <div style="font-size:0.78rem;color:#c8d6e5;margin-top:14px;line-height:1.8;">
        <b style="color:#fff;">Getting started</b> &mdash; use the sidebar on the left to move
        through the workflow:
        <br>&#128228; <b>Upload Session</b> &mdash; add a VHF transcript (typed, sample, or file).
        <br>&#128202; <b>Session Report</b> &mdash; review the scored compliance results and violations.
        <br>&#127891; <b>Training &amp; Practice</b> &mdash; work through the personalised drills the report generates.
      </div>
      <div style="margin-top:10px;font-size:0.72rem;color:#4a6480;">
        SpaceTime Technologies Oy
      </div>
    </div>
    """)

    if os.path.exists(fn_map_path):
        with open(fn_map_path, 'r', encoding='utf-8') as fh:
            fn_map_html = fh.read()
        components.html(fn_map_html, height=950, scrolling=True)
    else:
        html(
            '<div style="padding:14px 18px;border-radius:8px;'
            'background:rgba(231,76,60,0.08);border:1px solid rgba(231,76,60,0.25);'
            'font-size:0.78rem;color:#e74c3c;">'
            f'&#9888; Function map file not found at:<br><code>{fn_map_path}</code></div>'
        )

    st.markdown('</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# MAIN ROUTER
# ═════════════════════════════════════════════════════════════════════════════

def main():
    if not _auth_required:
        st.caption("⚠️ Supabase not configured — running without authentication "
                   "(local SQLite mode).")
    if not st.session_state.authenticated:
        render_login()
        return
    if not st.session_state.gdpr_accepted:
        render_gdpr_banner()
        return

    inject_css()
    render_header()
    page = render_sidebar()
    # Mobile-only page selector — hidden on desktop by CSS. Must render AFTER
    # render_sidebar() so it reads the settled active_page, and before the page
    # body so it sits at the top of the scroll on a phone.
    render_mobile_nav(page)

    # ── Visitor tracking ──────────────────────────────────────────────────────
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx as _get_ctx
        _ctx = _get_ctx()
        _sid = _ctx.session_id if _ctx else "unknown"

        _headers    = st.context.headers if hasattr(st, "context") else {}
        _ip         = (_headers.get("X-Forwarded-For", "")
                       or _headers.get("X-Real-Ip", "")
                       or _headers.get("Remote-Addr", "unknown"))
        _user_agent = _headers.get("User-Agent", "")

        visitor_tracker.record_visit(_sid, _ip, _user_agent, page)
    except Exception:
        pass   # tracking must never crash the app

    if   page == "Home":                page_home()
    elif page == "Upload Session":       page_upload_session()
    elif page == "Session Report":       page_session_report()
    elif page == "Training & Practice":  page_training_practice()


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — PRACTICE MODE
# ═════════════════════════════════════════════════════════════════════════════

def _save_practice_session(sc, role, role_label, history):
    """Build a session_data dict from completed practice exchanges and save it."""
    # 2026-08-28 MIGRATION: engine selected by ENGINE_MODE (default phase2).
    # Same signature and return shape; see smcp_analysis/dashboard_bridge.py.
    from smcp_analysis.dashboard_bridge import analyse_utterances as _au
    import datetime

    utterances_raw = [
        {"utterance": rec["user_text"],
         "speaker":   role,
         "timestamp": f"T{rec['step_n']:02d}"}
        for rec in history
    ]
    if not utterances_raw:
        st.session_state["_nav_goto"] = "📊  Session Report"
        return

    result   = _au(utterances_raw)
    form_meta = {
        "operator_id":    "PRACTICE",
        "vts_centre":     sc["title"],
        "session_date":   datetime.date.today(),
        "scenario":       f'{sc["title"]} (Practice)',
        "language":       "English",
        "training_phase": "Practice",
    }
    fname        = f'practice_{sc["id"]}_{role}.json'
    session_data = _build_session_data(result, form_meta, fname)

    st.session_state.loaded_session  = session_data
    session_store.save_session(session_data)
    st.session_state.session_history = session_store.load_history()

    # Navigate to Session Report
    st.session_state["_nav_goto"] = "📊  Session Report"

    # Reset practice state
    for _k in ["prac_state","prac_scenario","prac_role","prac_step",
               "prac_history","prac_user_steps"]:
        st.session_state.pop(_k, None)


def _render_practice_body():
    """Scripted SMCP practice mode with immediate per-utterance compliance feedback.

    Called as a sub-view of page_training_practice() (see _TP_TABS), not as a
    top-level nav page -- its own header/page-container div was dropped in
    favour of the parent's. If st.session_state["prac_suggested_variable"] is
    set (via the "Practice this" button on a flagged training-plan gap), the
    setup screen preselects the first scenario whose scripted exchanges
    exercise that SMCP variable, instead of defaulting to the first scenario
    in the list.
    """
    from smcp_data.scenarios import SCENARIOS, SCENARIO_MAP
    # 2026-08-28 MIGRATION: see smcp_analysis/dashboard_bridge.py
    from smcp_analysis.dashboard_bridge import analyse_utterances

    # ── Practice-specific session state defaults ──────────────────────────────
    for _k, _v in {
        "prac_state":      "setup",
        "prac_scenario":   None,
        "prac_role":       "OOW",
        "prac_step":       0,
        "prac_history":    [],
        "prac_user_steps": [],
    }.items():
        if _k not in st.session_state:
            st.session_state[_k] = _v

    prac_state = st.session_state.prac_state

    # ══════════════════════════════════════════════════════
    # A.  SETUP SCREEN
    # ══════════════════════════════════════════════════════
    if prac_state == "setup":

        suggested_var = st.session_state.pop("prac_suggested_variable", None)
        if suggested_var:
            html(
                '<div style="margin:0 36px 14px;padding:10px 14px;border-radius:8px;'
                'background:rgba(38,167,223,0.08);border:1px solid rgba(38,167,223,0.25);'
                f'font-size:0.78rem;color:#c8d6e5;">&#127919; Suggested because of your '
                f'<b>{suggested_var}</b> gap in the Training Plan &mdash; scenario '
                'preselected below, change it any time.</div>'
            )

        html('<div style="margin:0 36px 14px;">'
             '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
             'text-transform:uppercase;letter-spacing:0.8px;">Step 1 — Choose a Scenario</div>'
             '</div>')

        sc_titles = [s["title"] for s in SCENARIOS]
        default_idx = 0
        if suggested_var:
            for i, s in enumerate(SCENARIOS):
                if any(suggested_var in e.get("rules", []) for e in s["exchanges"]):
                    default_idx = i
                    break
        sel_title = st.selectbox("Scenario", sc_titles, index=default_idx,
                                 label_visibility="collapsed", key="prac_sc_sel")
        sc = SCENARIOS[sc_titles.index(sel_title)]

        html(
            '<div class="content-card" style="margin:8px 36px 20px;">'
            f'<div style="font-size:0.83rem;font-weight:600;color:#26a7df;margin-bottom:6px;">'
            f'{sc["title"]}</div>'
            f'<div style="font-size:0.83rem;color:#c8d6e5;line-height:1.7;">'
            f'{sc["description"]}</div>'
            f'<div style="margin-top:10px;font-size:0.73rem;color:#7a8fa6;">'
            f'{len(sc["exchanges"])} scripted exchanges</div>'
            '</div>'
        )

        html('<div style="margin:0 36px 12px;">'
             '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
             'text-transform:uppercase;letter-spacing:0.8px;">Step 2 — Choose Your Role</div>'
             '</div>')

        role_labels = [sc["role_oow"], sc["role_vts"]]
        sel_role_lbl = st.radio("Role", role_labels,
                                label_visibility="collapsed", key="prac_role_sel")
        user_role = "OOW" if sel_role_lbl == sc["role_oow"] else "VTS"

        preview_steps = [e for e in sc["exchanges"] if e["speaker"] != user_role]
        html(
            f'<div style="margin:8px 36px 24px;font-size:0.8rem;color:#7a8fa6;">'
            f'You will respond to <b style="color:#e8edf5;">{len(preview_steps)}</b> '
            f'transmissions as <b style="color:#26a7df;">{sel_role_lbl}</b>.</div>'
        )

        if st.button("▶  Start Practice", key="prac_start",
                     type="primary", use_container_width=False):
            st.session_state.prac_state      = "active"
            st.session_state.prac_scenario   = sc["id"]
            st.session_state.prac_role       = user_role
            st.session_state.prac_step       = 0
            st.session_state.prac_history    = []
            st.session_state.prac_user_steps = [
                e for e in sc["exchanges"] if e["speaker"] != user_role
            ]
            st.rerun()

    # ══════════════════════════════════════════════════════
    # B.  ACTIVE SCREEN
    # ══════════════════════════════════════════════════════
    elif prac_state == "active":
        sc         = SCENARIO_MAP[st.session_state.prac_scenario]
        role       = st.session_state.prac_role
        step       = st.session_state.prac_step
        history    = st.session_state.prac_history
        user_steps = st.session_state.prac_user_steps
        total      = len(user_steps)
        done       = step >= total

        role_label  = sc["role_oow"] if role == "OOW" else sc["role_vts"]
        other_label = sc["role_vts"] if role == "OOW" else sc["role_oow"]

        # ── Progress bar ──────────────────────────────────────────────────────
        pct = min(int((step / total) * 100), 100) if total else 100
        html(
            '<div style="margin:0 36px 18px;">'
            f'<div style="display:flex;justify-content:space-between;'
            f'font-size:0.72rem;color:#7a8fa6;margin-bottom:5px;">'
            f'<span>Scenario: <b style="color:#e8edf5;">{sc["title"]}</b>'
            f' &nbsp;·&nbsp; Role: <b style="color:#26a7df;">{role_label}</b></span>'
            f'<span>{step}/{total} exchanges</span></div>'
            f'<div style="height:4px;background:rgba(255,255,255,0.08);border-radius:2px;">'
            f'<div style="height:100%;width:{pct}%;background:#26a7df;border-radius:2px;">'
            f'</div></div></div>'
        )

        # ── Completed exchange history ─────────────────────────────────────────
        if history:
            html('<div style="margin:0 36px 10px;">'
                 '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
                 'text-transform:uppercase;letter-spacing:0.8px;">Exchange History</div>'
                 '</div>')
            for rec in history:
                # Incoming prompt
                html(
                    '<div style="margin:0 36px 4px;padding:10px 14px;border-radius:8px;'
                    'background:rgba(38,167,223,0.06);border-left:3px solid #26a7df;">'
                    f'<div style="font-size:0.65rem;font-weight:700;color:#26a7df;'
                    f'text-transform:uppercase;letter-spacing:0.7px;margin-bottom:3px;">'
                    f'📡 {other_label}</div>'
                    f'<div style="font-size:0.83rem;color:#c8d6e5;line-height:1.6;">'
                    f'{rec["prompt"]}</div></div>'
                )
                # User response with feedback
                viols    = rec.get("violations", [])
                has_crit = any(v["risk"] == "Critical" for v in viols)
                has_high = any(v["risk"] == "High"     for v in viols)
                bdr = ("#e74c3c" if has_crit else
                       "#f39c12" if has_high else
                       "#2ecc71" if not viols else "#26a7df")
                def _risk_bg(r):
                    if r == "Critical": return "#e74c3c"
                    if r == "High":     return "#f39c12"
                    return "#26a7df"
                badges = "".join(
                    f'<span style="padding:2px 6px;border-radius:10px;font-size:0.63rem;'
                    f'font-weight:700;color:#fff;margin-left:4px;'
                    f'background:{_risk_bg(v["risk"])};">'
                    f'{v["variable_id"]}</span>'
                    for v in viols
                )
                ok_pill = (
                    '<span style="padding:2px 6px;border-radius:10px;font-size:0.63rem;'
                    'font-weight:700;color:#fff;background:#2ecc71;margin-left:4px;">✓ OK</span>'
                    if not viols else ""
                )
                viol_detail = "".join(
                    f'<div style="margin-top:4px;font-size:0.74rem;color:#94a3b8;">'
                    f'<b style="color:#e8edf5;">{v["variable_id"]}</b>: {v["description"]}</div>'
                    for v in viols
                )
                html(
                    f'<div style="margin:0 36px 12px;padding:10px 14px;border-radius:8px;'
                    f'background:rgba(255,255,255,0.03);border-left:3px solid {bdr};">'
                    f'<div style="font-size:0.65rem;font-weight:700;color:#94a3b8;'
                    f'text-transform:uppercase;letter-spacing:0.7px;margin-bottom:3px;">'
                    f'🎤 {role_label} (you){badges}{ok_pill}</div>'
                    f'<div style="font-size:0.83rem;color:#e8edf5;line-height:1.6;">'
                    f'{rec["user_text"]}</div>'
                    f'{viol_detail}</div>'
                )

        # ── Done: auto-save and navigate ──────────────────────────────────────
        if done:
            html(
                '<div style="margin:0 36px 20px;padding:16px 18px;border-radius:10px;'
                'background:rgba(46,204,113,0.07);border:1px solid rgba(46,204,113,0.3);">'
                '<div style="font-size:0.95rem;font-weight:700;color:#2ecc71;margin-bottom:4px;">'
                '✓ Practice session complete!</div>'
                '<div style="font-size:0.82rem;color:#c8d6e5;">'
                'Saving and navigating to Session Report…</div></div>'
            )
            _save_practice_session(sc, role, role_label, history)
            st.rerun()

        else:
            # ── Current incoming prompt ───────────────────────────────────────
            cur = user_steps[step]
            html(
                '<div style="margin:0 36px 14px;">'
                f'<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
                f'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:10px;">'
                f'Incoming — Exchange {step + 1} of {total}</div>'
                '<div style="padding:16px 18px;border-radius:10px;'
                'background:rgba(38,167,223,0.07);border:1px solid rgba(38,167,223,0.28);">'
                f'<div style="font-size:0.67rem;font-weight:700;color:#26a7df;'
                f'text-transform:uppercase;letter-spacing:0.7px;margin-bottom:8px;">'
                f'📡 {other_label}</div>'
                f'<div style="font-size:0.92rem;color:#e8edf5;line-height:1.7;">'
                f'{cur["prompt"]}</div>'
                f'<div style="margin-top:10px;padding:8px 12px;border-radius:6px;'
                f'background:rgba(255,255,255,0.04);font-size:0.77rem;color:#94a3b8;">'
                f'💡 <b style="color:#c8d6e5;">Hint:</b> {cur["hint"]}</div>'
                '</div></div>'
            )

            # ── Response area ─────────────────────────────────────────────────
            html('<div style="margin:0 36px 8px;">'
                 '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
                 'text-transform:uppercase;letter-spacing:0.8px;">'
                 f'Your Response — as {role_label}</div></div>')

            # Voice input (graceful fallback if package not installed)
            stt_result = None
            try:
                from streamlit_mic_recorder import speech_to_text as _stt
                stt_result = _stt(
                    language="en",
                    start_prompt="🎤  Speak",
                    stop_prompt="⏹  Done",
                    just_once=True,
                    use_container_width=False,
                    key=f"stt_{step}",
                )
            except ImportError:
                html(
                    '<div style="margin:0 36px 6px;font-size:0.75rem;color:#4a6480;">'
                    '🎤 Voice input: install <code>streamlit-mic-recorder</code> to enable.</div>'
                )

            # Pre-fill text area if speech result arrived
            _ta_key = f"prac_ta_{step}"
            if stt_result and _ta_key not in st.session_state:
                st.session_state[_ta_key] = stt_result

            user_text = st.text_area(
                "Transmission",
                height=90,
                placeholder="Type your VHF transmission here, or use the 🎤 button above…",
                label_visibility="collapsed",
                key=_ta_key,
            )

            _c1, _c2, _c3 = st.columns([2, 2, 4])
            with _c1:
                send_btn = st.button("📤  Send", key=f"prac_send_{step}",
                                     type="primary", use_container_width=True)
            with _c2:
                end_btn = st.button("🏁  End & Analyse", key=f"prac_end_{step}",
                                    use_container_width=True)

            if send_btn:
                txt = user_text.strip()
                if not txt:
                    st.warning("Please type your transmission before sending.")
                else:
                    res   = analyse_utterances([
                        {"utterance": txt, "speaker": role, "timestamp": ""}
                    ])
                    viols = res["violations"]
                    history.append({
                        "prompt":     cur["prompt"],
                        "user_text":  txt,
                        "violations": viols,
                        "rules":      cur.get("rules", []),
                        "step_n":     step + 1,
                    })
                    st.session_state.prac_history = history
                    st.session_state.prac_step    = step + 1
                    st.session_state.pop(_ta_key, None)
                    st.rerun()

            elif end_btn:
                st.session_state.prac_step = total
                st.rerun()

        # ── Reset button ──────────────────────────────────────────────────────
        if st.button("↩  Start Over", key="prac_reset"):
            for _k in ["prac_state","prac_scenario","prac_role",
                       "prac_step","prac_history","prac_user_steps"]:
                st.session_state.pop(_k, None)
            st.rerun()


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — UPLOAD SESSION
# ═════════════════════════════════════════════════════════════════════════════

AUDIO_TYPES = ("wav", "mp3", "m4a", "flac", "ogg")


def _format_pill(label: str, color: str, tooltip: str) -> str:
    """Return an HTML pill badge for the file-type legend in the upload page."""
    return (
        f'<span title="{tooltip}" style="display:inline-flex;align-items:center;'
        f'gap:5px;padding:4px 10px;border-radius:20px;font-size:0.7rem;font-weight:700;'
        f'color:#fff;background:{color};letter-spacing:0.4px;cursor:default;">'
        f'{label}</span>'
    )


# _split_speaker_label() now lives in smcp_analysis/text_parsing.py (imported
# near the top of this file as `_split_speaker_label`) so mvp/app.py can share
# the exact same parser instead of duplicating the regex. See that module's
# docstring for the full explanation of what this does and doesn't do.


def _parse_uploaded_transcript(uploaded):
    """
    Parse one uploaded file (CSV / XLSX / DOCX / TXT / WAV / MP3) into the
    row/sheet structure analyse_utterances() and _build_session_data() expect.

    2026-08-25: extracted out of page_upload_session() so the single-file and
    batch-upload flows share exactly one parsing path — before this, adding
    batch upload would have meant a second, easily-diverging copy of this
    logic.

    Returns a dict: fname, ext, rows, sheets, session_meta_raw, parse_error.
    parse_error is None on success. ext in AUDIO_TYPES always returns empty
    rows/sheets with parse_error=None: a recording goes through
    components/audio_panel.py instead, and callers branch on ext.
    """
    import io, csv
    import pandas as pd

    fname = uploaded.name
    ext   = fname.rsplit(".", 1)[-1].lower()
    rows, parse_error, sheets = [], None, {}
    session_meta_raw = {}

    if ext in AUDIO_TYPES:
        return {"fname": fname, "ext": ext, "rows": [], "sheets": {},
                "session_meta_raw": {}, "parse_error": None}

    try:
        if ext == "csv":
            content = uploaded.read().decode("utf-8", errors="replace")
            reader  = csv.DictReader(io.StringIO(content))
            rows    = [r for r in reader if any(str(v).strip() for v in r.values())]
            sheets  = {"All Exchanges": rows}

        elif ext == "xlsx":
            xl = pd.read_excel(uploaded, sheet_name=None, dtype=str)
            sheet_names = list(xl.keys())
            first_sheet = xl[sheet_names[0]].fillna("")
            if first_sheet.shape[1] >= 2:
                for _, row in first_sheet.iterrows():
                    k = str(row.iloc[0]).strip()
                    v = str(row.iloc[1]).strip()
                    if k and v:
                        session_meta_raw[k] = v
            for sname in sheet_names[1:]:
                df = xl[sname].fillna("")
                sheet_rows = df.to_dict(orient="records")
                sheet_rows = [r for r in sheet_rows if any(str(v).strip() for v in r.values())]
                if sheet_rows:
                    sheets[sname] = sheet_rows
            rows = [dict(r, _theme=sname) for sname, srows in sheets.items() for r in srows]

        elif ext == "docx":
            from docx import Document
            doc = Document(uploaded)
            current_theme = "General"
            sheets = {}
            for p in doc.paragraphs:
                txt = p.text.strip()
                if not txt:
                    continue
                if p.style.name.startswith("Heading"):
                    current_theme = txt
                else:
                    # Text-format speaker parsing: pulls "VESSEL:" / "STATION
                    # VTS -" style labels off the front of the line instead
                    # of discarding them. See _split_speaker_label docstring.
                    speaker, utterance = _split_speaker_label(txt)
                    row = {"utterance": utterance}
                    if speaker:
                        row["speaker"] = speaker
                    sheets.setdefault(current_theme, []).append(row)
            rows = [dict(r, _theme=t) for t, rs in sheets.items() for r in rs]

        elif ext == "txt":
            # Plain-text transcript: one line = one utterance. Same
            # text-format speaker-label convention as the DOCX branch above
            # ("VESSEL:" / "STATION VTS -" at the start of a line) via
            # _split_speaker_label — no headings, so everything lands in a
            # single "General" theme rather than being split into tabs.
            content = uploaded.read().decode("utf-8", errors="replace")
            parsed_rows = parse_transcript_text(content)
            sheets = {"General": parsed_rows} if parsed_rows else {}
            rows = [dict(r, _theme=t) for t, rs in sheets.items() for r in rs]

    except Exception as e:
        parse_error = str(e)

    # Fallback for any format (including a CSV/XLSX row with an empty
    # speaker cell): if the utterance text itself starts with a "VESSEL:"
    # style label, use it. Never overwrites a speaker value that's already
    # present.
    for _r in rows:
        if not str(_r.get("speaker", "")).strip():
            _sp, _utt = _split_speaker_label(str(_r.get("utterance", "")))
            if _sp:
                _r["speaker"] = _sp
                _r["utterance"] = _utt

    return {
        "fname": fname, "ext": ext, "rows": rows, "sheets": sheets,
        "session_meta_raw": session_meta_raw, "parse_error": parse_error,
    }


def _default_operator_id_from_filename(fname: str) -> str:
    """Best-effort default Operator ID for batch upload — the filename minus
    extension, so a batch of e.g. OP-042.csv / OP-043.csv pre-fills sensible
    values the instructor can still overwrite. Not a guess at identity from
    content — same "declared, not inferred" stance as everywhere else in this
    page."""
    return fname.rsplit(".", 1)[0].strip()


def _analyse_and_save_session(rows, sheets, score_speakers, id_standard, form_meta, fname):
    """
    Run analyse_utterances() (per-sheet if the upload has multiple theme tabs,
    single-pass otherwise), roll the result into one session_data dict via
    _build_session_data(), persist it, and return (session_data, warning).

    2026-08-25: extracted out of page_upload_session() so the single-file and
    batch-upload flows score and save a file identically — this is the exact
    logic the single-file path always used, unchanged.

    `warning` is a plain-text message when the speaker filter matched nothing
    in this file (None otherwise); the caller decides how to render it, since
    the single-file and batch flows show it differently.
    """
    # 2026-08-28 MIGRATION: ENGINE_MODE picks the engine (default phase2).
    # Phase 1 remains reachable with ENGINE_MODE=phase1 — see
    # smcp_analysis/compliance_adapter.py for the rollback path.
    from smcp_analysis.dashboard_bridge import analyse_utterances

    if sheets and len(sheets) > 1:
        theme_results = {t: analyse_utterances(rs, score_speakers=score_speakers,
                                               identification_standard=id_standard)
                         for t, rs in sheets.items()}
        all_utts  = [u for r in theme_results.values() for u in r["utterances"]]
        all_viols = [v for r in theme_results.values() for v in r["violations"]]
        # Rates here must use the same denominator the engine uses: scored
        # turns only. Counting context turns would understate compliance by
        # the size of the vessel side.
        scored_u  = [u for u in all_utts if u.get("scored", True)]
        total_u   = len(scored_u)
        context_u = len(all_utts) - total_u
        clean_u   = sum(1 for u in scored_u if not u["violations"])
        result = {
            "utterances":  all_utts,
            "violations":  all_viols,
            "ts_present":  any(r["ts_present"] for r in theme_results.values()),
            "ts_sorted":   any(r["ts_sorted"]  for r in theme_results.values()),
            "theme_results": theme_results,
            "identification_standard": id_standard,
            # One tab that escalates stops the score for the whole session.
            "escalated":   any(r.get("escalated") for r in theme_results.values()),
            "alerts":      [a for r in theme_results.values() for a in r.get("alerts", [])],
            "engine":      next(iter(theme_results.values())).get("engine", ""),
            "engine_version": next(iter(theme_results.values())).get("engine_version", ""),
            "diagnostics": {
                **next(iter(theme_results.values())).get("diagnostics", {}),
                "errors": [e for r in theme_results.values()
                           for e in r.get("diagnostics", {}).get("errors", [])],
            },
            "speaker_filter": {
                "active":  bool(score_speakers),
                "roles":   list(score_speakers or []),
                "scored":  total_u,
                "context": context_u,
            },
            "kpi": {
                "check_compliance_rate": (
                    round((sum(r["kpi"]["checks_run"] for r in theme_results.values())
                           - sum(r["kpi"]["checks_failed"] for r in theme_results.values()))
                          / sum(r["kpi"]["checks_run"] for r in theme_results.values()) * 100, 1)
                    if sum(r["kpi"]["checks_run"] for r in theme_results.values()) else 0.0),
                "checks_run":    sum(r["kpi"]["checks_run"]    for r in theme_results.values()),
                "checks_passed": sum(r["kpi"]["checks_passed"] for r in theme_results.values()),
                "checks_failed": sum(r["kpi"]["checks_failed"] for r in theme_results.values()),
                "clean_turn_rate":  round(clean_u / total_u * 100, 1) if total_u else 0,
                "clean_utterances": clean_u,
                "compliance_rate":     round(clean_u / total_u * 100, 1) if total_u else 0,
                "total_utterances":    total_u,
                "context_utterances":  context_u,
                "checks_not_evaluable": sum(r["kpi"].get("checks_not_evaluable", 0)
                                            for r in theme_results.values()),
                "checks_errored": sum(r["kpi"].get("checks_errored", 0)
                                      for r in theme_results.values()),
                "total_violations":    len(all_viols),
                "critical_violations": sum(1 for v in all_viols if v["risk"] == "Critical"),
                "high_violations":     sum(1 for v in all_viols if v["risk"] == "High"),
                "advisory_violations": sum(1 for v in all_viols if v["risk"] == "Advisory"),
            },
            "theme_scores": {
                t: r["theme_scores"] for t, r in theme_results.items()
            },
        }
    else:
        result = analyse_utterances(rows, score_speakers=score_speakers,
                                    identification_standard=id_standard)
        result["theme_results"] = None

    if result.get("escalated"):
        for _rate in ("check_compliance_rate", "clean_turn_rate", "compliance_rate"):
            result["kpi"][_rate] = None

    # A filter that matched nothing means the upload has no usable speaker
    # labels — not a silent VTS. Say so instead of presenting a rate computed
    # over zero turns.
    warning = None
    _sf = result.get("speaker_filter", {})
    if _sf.get("active") and _sf.get("scored", 0) == 0:
        warning = ("No VTS turns found. VTS-only scoring was on, but no turn "
                   "in this file carries a VTS speaker label, so nothing was "
                   "scored.")

    # Build the theme_scores dict (flatten multi-theme if needed)
    if result.get("theme_results"):
        # Average theme scores across sheets
        from collections import defaultdict
        ts_accum: dict = defaultdict(list)
        for sheet_ts in result["theme_scores"].values():
            if isinstance(sheet_ts, dict):
                for k, v in sheet_ts.items():
                    if v is not None:
                        ts_accum[k].append(v)
        flat_theme_scores = {
            k: round(sum(vs) / len(vs), 1) if vs else None
            for k, vs in ts_accum.items()
        }
    else:
        flat_theme_scores = result.get("theme_scores", {})

    result_for_build = dict(result, theme_scores=flat_theme_scores)
    session_data = _build_session_data(result_for_build, form_meta, fname)

    # ── Persist to disk (survives logout/refresh) ─────────────────────────────
    session_store.save_session(session_data)

    return session_data, warning


def page_upload_session():
    html('<div class="page-section-header">'
         '<div class="section-heading">&#128228; Upload Session</div>'
         '<div class="section-subtext">Upload one or more transcript or audio files to analyse VHF communication sessions.</div>'
         '</div>')

    st.markdown('<div class="page-container">', unsafe_allow_html=True)

    html('<div style="margin:0 36px 12px;">'
         '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
         'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:10px;">Step 1 — Select File(s)</div>'
         '</div>')

    # 2026-08-25: accept_multiple_files=True — batch upload. Each file becomes
    # its OWN saved session (not merged into one), because files in a batch
    # are typically different operators/exercises with their own compliance
    # rate; averaging them into a single session would misrepresent both.
    # A single file still gets the original one-file flow below, unchanged.
    uploaded_files = st.file_uploader(
        label="Upload transcript or audio",
        type=["csv", "xlsx", "docx", "txt", *AUDIO_TYPES],
        accept_multiple_files=True,
        help="CSV / Excel / Word / Text: analysed immediately. Recordings: "
             "transcribed first, for you to check before scoring. Select multiple "
             "transcripts to batch-analyse them as separate sessions.",
        label_visibility="collapsed",
    )

    html(
        '<div style="margin:8px 36px 20px;display:flex;gap:10px;flex-wrap:wrap;">' +
        _format_pill("CSV",       "#2ecc71", "speaker, timestamp, utterance columns") +
        _format_pill("XLSX",      "#26a7df", "Sheet 1: metadata  •  Sheets 2+: thematic exchanges") +
        _format_pill("DOCX",      "#9b59b6", "each paragraph = one utterance") +
        _format_pill("TXT",       "#f39c12", "each line = one utterance  •  optional \"SPEAKER:\" label") +
        _format_pill("WAV / MP3 / M4A / FLAC / OGG", "#e67e22", "transcribed with speakers separated, then checked by you") +
        '</div>'
    )

    html(
        '<div style="margin:0 36px 18px;padding:14px 18px;border-radius:10px;'
        'background:rgba(38,167,223,0.05);border:1px solid rgba(38,167,223,0.18);">'
        '<div style="font-size:0.72rem;font-weight:700;color:#26a7df;'
        'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:10px;">'
        '📉 Expected Excel Structure</div>'
        '<div style="display:flex;gap:28px;flex-wrap:wrap;">'
        '<div style="min-width:200px;">'
        '<div style="font-size:0.73rem;font-weight:600;color:#94a3b8;margin-bottom:6px;">'
        'Sheet 1 — Session Info (key / value)</div>'
        '<table style="font-family:monospace;font-size:0.72rem;color:#c8d6e5;'
        'background:rgba(0,0,0,0.25);padding:8px 10px;border-radius:6px;border-collapse:collapse;">'
        '<tr><td style="color:#94a3b8;padding-right:14px;">operator_id</td><td>OP-042</td></tr>'
        '<tr><td style="color:#94a3b8;padding-right:14px;">vessel_name</td><td>MV Baltic Star</td></tr>'
        '<tr><td style="color:#94a3b8;padding-right:14px;">date</td><td>2026-05-18</td></tr>'
        '</table></div>'
        '<div style="min-width:340px;">'
        '<div style="font-size:0.73rem;font-weight:600;color:#94a3b8;margin-bottom:6px;">'
        'Sheet 2+ — one sheet per thematic area, rows = exchanges</div>'
        '<table style="font-family:monospace;font-size:0.72rem;color:#c8d6e5;'
        'background:rgba(0,0,0,0.25);padding:8px 10px;border-radius:6px;border-collapse:collapse;">'
        '<tr style="color:#26a7df;">'
        '<td style="padding-right:12px;">speaker</td>'
        '<td style="padding-right:12px;">timestamp</td>'
        '<td style="padding-right:12px;">utterance</td>'
        '<td style="color:#7a8fa6;">exchange_type *</td></tr>'
        '<tr><td>OOW</td><td>00:01:23</td><td>Tallinn Radio, THIS IS…</td><td style="color:#7a8fa6;">Initial Call</td></tr>'
        '<tr><td>VTS</td><td>00:01:35</td><td>THIS IS Tallinn Radio…</td><td style="color:#7a8fa6;">Acknowledgement</td></tr>'
        '</table>'
        '<div style="font-size:0.68rem;color:#4a6480;margin-top:5px;">'
        '* <b>exchange_type</b> is optional — groups exchanges within a theme tab.</div>'
        '</div></div></div>'
    )

    if not uploaded_files:
        html('<div class="content-card" style="margin:0 36px 24px;text-align:center;padding:40px;">'
             '<div style="font-size:2.5rem;margin-bottom:10px;">&#128228;</div>'
             '<div style="color:#4a6480;font-size:0.9rem;">No file selected yet. '
             'Choose one or more files above to continue.</div></div>')
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # ═══════════════════════════════════════════════════════════════════════
    # SINGLE FILE — unchanged behaviour, just calling the extracted helpers.
    # ═══════════════════════════════════════════════════════════════════════
    if len(uploaded_files) == 1:
        uploaded = uploaded_files[0]
        parsed = _parse_uploaded_transcript(uploaded)
        fname, ext = parsed["fname"], parsed["ext"]

        if ext in AUDIO_TYPES:
            from components.audio_panel import render_audio_panel
            parsed = render_audio_panel(uploaded)
            if parsed is None:
                st.markdown('</div>', unsafe_allow_html=True)
                return

        rows, sheets = parsed["rows"], parsed["sheets"]
        session_meta_raw, parse_error = parsed["session_meta_raw"], parsed["parse_error"]

        if parse_error:
            html('<div class="content-card" style="margin:0 36px 24px;'
                 'border-left:4px solid #e74c3c;">'
                 '<div style="font-size:0.88rem;color:#e74c3c;">'
                 '&#10060; Parse error: ' + parse_error + '</div></div>')
            st.markdown('</div>', unsafe_allow_html=True)
            return

        total_rows = len(rows)
        num_themes = len(sheets) if sheets else 1

        html(
            '<div style="margin:0 36px 20px;padding:14px 18px;border-radius:10px;'
            'background:rgba(46,204,113,0.07);border:1px solid rgba(46,204,113,0.3);">'
            '<div style="font-size:0.9rem;font-weight:600;color:#2ecc71;margin-bottom:4px;">'
            f'&#10003; {fname} uploaded successfully</div>'
            '<div style="font-size:0.82rem;color:#7a8fa6;">'
            f'{total_rows} utterances across {num_themes} scenario tab{"s" if num_themes != 1 else ""} detected. '
            'Fill in the session details below, then click <b style="color:#e8edf5;">Analyse Session</b>.</div>'
            '</div>'
        )

        html('<div style="margin:0 36px 10px;">'
             '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
             'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:10px;">'
             'Step 2 — Tag This Session (F1.3)</div></div>')

        col1, col2 = st.columns(2)
        with col1:
            operator_id  = st.text_input("Operator ID", placeholder="e.g. OP-042",
                                         value=session_meta_raw.get("operator_id", ""))
            vts_centre   = st.text_input("VTS Centre",  placeholder="e.g. Tallinn VTS",
                                         value=session_meta_raw.get("vessel_name", ""))
            session_date = st.date_input("Session Date")
        with col2:
            from smcp_data.scenario_areas import SCENARIO_AREA_LABELS
            scenario = st.selectbox("Scenario Type", SCENARIO_AREA_LABELS)
            language = st.selectbox("Language", [
                "English", "Finnish", "Estonian", "Swedish", "Other"])
            training_phase = st.selectbox("Training Phase", [
                "Pre-assessment", "Module 1–3", "Module 4–6",
                "Module 7 (Full Scenario)", "Post-assessment"])

        html('<div style="margin:14px 36px 0;">'
             '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
             'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:6px;">'
             'Step 3 — Scoring Scope</div></div>')
        vts_only = st.checkbox(
            "Score VTS turns only (vessel turns kept as unscored context)",
            value=False,
            key="upload_vts_only",
            help="The vessel side of a scripted scenario is a fixed correct prompt. "
                 "Tick this to grade only the VTS operator's replies — vessel turns "
                 "still appear in the transcript but are excluded from every rate.",
        )
        score_speakers = {"VTS"} if vts_only else None

        id_standard = st.radio(
            "Identification standard (V1.1)",
            options=["corpus", "procedural"],
            format_func=lambda s: {
                "corpus":     "Corpus coding standard — THIS IS required on every turn (default)",
                "procedural": "SMCP calling format — identification on the opening call and reply only",
            }[s],
            index=0,
            key="upload_id_standard",
            help="The annotated corpus codes a missing THIS IS as a violation on every "
                 "turn, continuations included, and V1.1's 0.998 F1 was measured that "
                 "way. The procedural reading treats THIS IS as the calling format for "
                 "establishing contact and accepts addressee + calling station instead. "
                 "Results from the two are not comparable — the standard used is "
                 "recorded with the session.",
        )
        if id_standard != "corpus":
            html('<div style="margin:4px 36px 12px;padding:10px 14px;border-radius:8px;'
                 'background:rgba(38,167,223,0.08);border:1px solid rgba(38,167,223,0.35);'
                 'color:#26a7df;font-size:0.82rem;">&#9432; Non-default standard. '
                 'V1.1 results will not be comparable with sessions scored under the '
                 'corpus standard, or with the published precision/recall figures.</div>')

        # 2026-08-28 MIGRATION. Under the Phase 2 graph engine this control has no
        # effect: R2 implements the PROCEDURAL reading unconditionally and the
        # graph engine has no corpus mode. Saying so is the point — a toggle that
        # silently does nothing would let an instructor believe a session was
        # scored under a standard that was never applied, and that standard is
        # recorded on the stored session. The bridge reports what actually ran via
        # standard_effective; this warns before the run rather than after.
        from smcp_analysis.dashboard_bridge import active_mode as _engine_mode
        if _engine_mode() != "phase1":
            html('<div style="margin:4px 36px 12px;padding:10px 14px;border-radius:8px;'
                 'background:rgba(243,156,18,0.10);border:1px solid rgba(243,156,18,0.40);'
                 'color:#f39c12;font-size:0.82rem;">&#9888; <b>Phase 2 engine active.</b> '
                 'Identification is assessed on the opening call only (the SMCP '
                 'procedural reading). The corpus standard &mdash; THIS IS on every '
                 'turn &mdash; is not available in this engine, so this session is '
                 'recorded as <b>procedural</b> whatever is selected above. Set '
                 '<code>ENGINE_MODE=phase1</code> to score under the corpus standard.'
                 '</div>')
        st.markdown("<div style='margin-bottom:14px;'></div>", unsafe_allow_html=True)
        run_analysis = st.button("&#128269;  Analyse Session", key="upload_submit")

        if run_analysis:
            if not operator_id.strip():
                html('<div style="margin:8px 0 12px;padding:10px 14px;border-radius:8px;'
                     'background:rgba(231,76,60,0.1);border:1px solid rgba(231,76,60,0.4);'
                     'color:#e74c3c;font-size:0.85rem;">&#9888; Please enter an Operator ID.</div>')
            else:
                form_meta = {
                    "operator_id":  operator_id.strip(),
                    "vts_centre":   vts_centre.strip(),
                    "session_date": session_date,
                    "scenario":     scenario,
                    # Recorded per session so a stored result is always traceable to
                    # the standard that produced it. Sessions predating 2026-08-25
                    # have no such key — read with .get(..., "corpus"), which is what
                    # they were in fact scored under.
                    "identification_standard": id_standard,
                    "vts_only_scoring":        bool(score_speakers),
                    "language":     language,
                    "training_phase": training_phase,
                    "source":       parsed.get("source", "transcript"),
                    "asr":          parsed.get("asr"),
                }
                with st.spinner("Analysing session against SMCP variables…"):
                    session_data, warning = _analyse_and_save_session(
                        rows, sheets, score_speakers, id_standard, form_meta, fname)

                if warning:
                    html('<div style="margin:8px 36px 12px;padding:10px 14px;border-radius:8px;'
                         'background:rgba(243,156,18,0.1);border:1px solid rgba(243,156,18,0.4);'
                         'color:#f39c12;font-size:0.85rem;">&#9888; <b>' + warning + '</b> '
                         'Check the speaker column, or untick <b>Score VTS turns only</b> '
                         'to score every turn.</div>')

                # Save as the active loaded session
                st.session_state.loaded_session = session_data
                # ── Sync in-memory history from the updated disk index ────────
                st.session_state.session_history = session_store.load_history()
                # ── Auto-navigate to Session Report ─────────────────
                st.session_state["_nav_goto"] = "📊  Session Report"
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # ═══════════════════════════════════════════════════════════════════════
    # BATCH MODE (2+ files) — each file becomes its own saved session. See the
    # docstrings on _parse_uploaded_transcript / _analyse_and_save_session:
    # this branch is what they were extracted for.
    # ═══════════════════════════════════════════════════════════════════════
    parsed_files = [_parse_uploaded_transcript(f) for f in uploaded_files]
    audio_files  = [p for p in parsed_files if p["ext"] in AUDIO_TYPES]
    error_files  = [p for p in parsed_files if p["ext"] not in AUDIO_TYPES and p["parse_error"]]
    usable_files = [p for p in parsed_files if p["ext"] not in AUDIO_TYPES and not p["parse_error"]]

    _n = len(uploaded_files)
    html(
        '<div style="margin:0 36px 16px;padding:14px 18px;border-radius:10px;'
        'background:rgba(46,204,113,0.07);border:1px solid rgba(46,204,113,0.3);">'
        '<div style="font-size:0.9rem;font-weight:600;color:#2ecc71;margin-bottom:4px;">'
        f'&#10003; {_n} files selected</div>'
        '<div style="font-size:0.82rem;color:#7a8fa6;">'
        f'{len(usable_files)} ready to analyse'
        + (f' &middot; {len(error_files)} failed to parse' if error_files else '')
        + (f' &middot; {len(audio_files)} recordings (one at a time)' if audio_files else '')
        + '. Each file below will be saved as its own session.</div></div>'
    )

    if audio_files:
        _names = ", ".join(p["fname"] for p in audio_files)
        html('<div style="margin:0 36px 12px;padding:10px 14px;border-radius:8px;'
             'background:rgba(148,163,184,0.08);border:1px solid rgba(148,163,184,0.3);'
             'color:#94a3b8;font-size:0.82rem;">&#127908; Skipped. A recording needs its transcript checked, so upload each one on its own: '
             f'{_names}</div>')

    if error_files:
        for p in error_files:
            html('<div style="margin:0 36px 8px;padding:10px 14px;border-radius:8px;'
                 'background:rgba(231,76,60,0.1);border:1px solid rgba(231,76,60,0.4);'
                 f'color:#e74c3c;font-size:0.82rem;">&#10060; <b>{p["fname"]}</b> — parse error: '
                 f'{p["parse_error"]}</div>')

    if not usable_files:
        html('<div class="content-card" style="margin:0 36px 24px;text-align:center;padding:24px;">'
             '<div style="color:#4a6480;font-size:0.9rem;">Nothing left to analyse in this batch.</div></div>')
        st.markdown('</div>', unsafe_allow_html=True)
        return

    html('<div class="content-card" style="margin:0 36px 20px;">'
         '<div class="content-card-title">Files In This Batch</div>')
    _batch_files_df = pd.DataFrame([
        {"File": p["fname"], "Utterances": len(p["rows"]),
         "Theme tabs": len(p["sheets"]) if p["sheets"] else 1}
        for p in usable_files
    ])
    st.dataframe(_batch_files_df, use_container_width=True, hide_index=True)
    html('</div>')

    html('<div style="margin:0 36px 10px;">'
         '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
         'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:10px;">'
         'Step 2 — Tag This Batch</div>'
         '<div style="font-size:0.78rem;color:#7a8fa6;margin-bottom:10px;">'
         'VTS Centre, date, scenario, language and training phase apply to every '
         'session in this batch — they describe the exercise, not one file.</div></div>')

    col1, col2 = st.columns(2)
    with col1:
        vts_centre   = st.text_input("VTS Centre", placeholder="e.g. Tallinn VTS",
                                     key="batch_vts_centre")
        session_date = st.date_input("Session Date", key="batch_session_date")
    with col2:
        from smcp_data.scenario_areas import SCENARIO_AREA_LABELS
        scenario = st.selectbox("Scenario Type", SCENARIO_AREA_LABELS, key="batch_scenario")
        language = st.selectbox("Language", [
            "English", "Finnish", "Estonian", "Swedish", "Other"], key="batch_language")
        training_phase = st.selectbox("Training Phase", [
            "Pre-assessment", "Module 1–3", "Module 4–6",
            "Module 7 (Full Scenario)", "Post-assessment"], key="batch_training_phase")

    html('<div style="margin:14px 36px 6px;">'
         '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
         'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:6px;">'
         'Step 3 — Operator ID Per File</div>'
         '<div style="font-size:0.78rem;color:#7a8fa6;margin-bottom:6px;">'
         'Each file is a different session and needs its own Operator ID — pre-filled '
         'from the filename (or the file\'s own metadata sheet, for XLSX), edit as needed.</div></div>')
    operator_ids = {}
    for p in usable_files:
        _default = p["session_meta_raw"].get("operator_id", "") or _default_operator_id_from_filename(p["fname"])
        operator_ids[p["fname"]] = st.text_input(
            f'Operator ID — {p["fname"]}', value=_default, key=f'batch_op_{p["fname"]}')

    html('<div style="margin:14px 36px 0;">'
         '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
         'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:6px;">'
         'Step 4 — Scoring Scope</div></div>')
    vts_only = st.checkbox(
        "Score VTS turns only (vessel turns kept as unscored context)",
        value=False, key="batch_vts_only",
        help="Applies to every session in this batch. The vessel side of a scripted "
             "scenario is a fixed correct prompt — tick this to grade only the VTS "
             "operator's replies.",
    )
    score_speakers = {"VTS"} if vts_only else None

    id_standard = st.radio(
        "Identification standard (V1.1)",
        options=["corpus", "procedural"],
        format_func=lambda s: {
            "corpus":     "Corpus coding standard — THIS IS required on every turn (default)",
            "procedural": "SMCP calling format — identification on the opening call and reply only",
        }[s],
        index=0, key="batch_id_standard",
        help="Applies to every session in this batch. Results from the two standards "
             "are not comparable — see the single-file uploader's help text for the "
             "gold-corpus evidence behind each.",
    )
    if id_standard != "corpus":
        html('<div style="margin:4px 36px 12px;padding:10px 14px;border-radius:8px;'
             'background:rgba(38,167,223,0.08);border:1px solid rgba(38,167,223,0.35);'
             'color:#26a7df;font-size:0.82rem;">&#9432; Non-default standard applied to '
             'the whole batch — not comparable with sessions scored under the corpus '
             'standard.</div>')

    # 2026-08-28 MIGRATION. Applies to the whole batch. Under the Phase 2
    # graph engine this control has no effect: R2 implements the PROCEDURAL
    # reading unconditionally and the graph engine has no corpus mode. A toggle
    # that silently does nothing would let an instructor believe these sessions
    # were scored under a standard that was never applied — and the standard is
    # recorded on every stored session.
    from smcp_analysis.dashboard_bridge import active_mode as _engine_mode
    if _engine_mode() != "phase1":
        html('<div style="margin:4px 36px 12px;padding:10px 14px;border-radius:8px;'
             'background:rgba(243,156,18,0.10);border:1px solid rgba(243,156,18,0.40);'
             'color:#f39c12;font-size:0.82rem;">&#9888; <b>Phase 2 engine active.</b> '
             'Identification is assessed on the opening call only (the SMCP '
             'procedural reading). Every session in this batch is recorded as '
             '<b>procedural</b> whatever is selected above. Set '
             '<code>ENGINE_MODE=phase1</code> to score under the corpus standard.'
             '</div>')
    st.markdown("<div style='margin-bottom:14px;'></div>", unsafe_allow_html=True)
    run_batch = st.button(f"&#128269;  Analyse All {len(usable_files)} Sessions",
                          key="upload_batch_submit")

    if run_batch:
        _missing = [p["fname"] for p in usable_files if not operator_ids[p["fname"]].strip()]
        if _missing:
            html('<div style="margin:8px 0 12px;padding:10px 14px;border-radius:8px;'
                 'background:rgba(231,76,60,0.1);border:1px solid rgba(231,76,60,0.4);'
                 'color:#e74c3c;font-size:0.85rem;">&#9888; Please enter an Operator ID for: '
                 + ", ".join(_missing) + '</div>')
        else:
            batch_results = []
            with st.spinner(f"Analysing {len(usable_files)} sessions against SMCP variables…"):
                for p in usable_files:
                    form_meta = {
                        "operator_id":  operator_ids[p["fname"]].strip(),
                        "vts_centre":   vts_centre.strip(),
                        "session_date": session_date,
                        "scenario":     scenario,
                        "identification_standard": id_standard,
                        "vts_only_scoring":        bool(score_speakers),
                        "language":     language,
                        "training_phase": training_phase,
                    }
                    try:
                        session_data, warning = _analyse_and_save_session(
                            p["rows"], p["sheets"], score_speakers, id_standard,
                            form_meta, p["fname"])
                        batch_results.append({
                            "fname": p["fname"], "operator_id": form_meta["operator_id"],
                            "session_data": session_data, "warning": warning, "error": None,
                        })
                    except Exception as e:
                        batch_results.append({
                            "fname": p["fname"], "operator_id": form_meta["operator_id"],
                            "session_data": None, "warning": None, "error": str(e),
                        })

            # ── Sync in-memory history from the updated disk index ────────────
            st.session_state.session_history = session_store.load_history()

            n_ok   = sum(1 for r in batch_results if r["session_data"] is not None)
            n_fail = len(batch_results) - n_ok
            html(
                '<div style="margin:16px 36px 12px;padding:14px 18px;border-radius:10px;'
                'background:rgba(46,204,113,0.07);border:1px solid rgba(46,204,113,0.3);">'
                f'<div style="font-size:0.9rem;font-weight:600;color:#2ecc71;">'
                f'&#10003; {n_ok} of {len(batch_results)} sessions saved.'
                + (f' {n_fail} failed — see below.' if n_fail else '')
                + '</div></div>'
            )

            html('<div class="content-card" style="margin:0 36px 24px;">'
                 '<div class="content-card-title">Batch Results</div>')
            for r in batch_results:
                cols = st.columns([3, 2, 2, 3, 1])
                cols[0].write(r["fname"])
                cols[1].write(r["operator_id"])
                if r["session_data"] is not None:
                    cols[2].write(_rate_label(r["session_data"]["KPI_SUMMARY"]["compliance_rate"])[0])
                    cols[3].write(("⚠️ " + r["warning"]) if r["warning"] else "✅ Saved")
                    if cols[4].button("View", key=f'batch_view_{r["fname"]}'):
                        st.session_state.loaded_session = r["session_data"]
                        st.session_state["_nav_goto"] = "📊  Session Report"
                        st.rerun()
                else:
                    cols[2].write("—")
                    cols[3].write(f'❌ {r["error"]}')
                    cols[4].write("")
            html('</div>')

    st.markdown('</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
