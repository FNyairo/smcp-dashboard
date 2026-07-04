import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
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

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SMCP Compliance Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()
html('<meta name="viewport" content="width=device-width, initial-scale=1.0">')

# ── Credentials ───────────────────────────────────────────────────────────────
USERS = {"admin": "smcp2026"}

# ── Session state ─────────────────────────────────────────────────────────────
_defaults = {
    "authenticated":  True,   # LOGIN DISABLED — set False to re-enable
    "gdpr_accepted":  True,   # GDPR BANNER DISABLED — set False to re-enable
    "current_user":   "admin",
    "active_page":    "Home",
    "login_error":    False,
    "login_mode":     "login",   # "login" | "reset"
    "reset_sent":     False,
    "loaded_session": None,      # dict built by _build_session_data(), or None
    "session_history": [],       # list of summary records for each analysed session
    "pending_load_id": None,     # session_id to load from disk on next rerun
    "home_view":       "home",   # "home" | "map" — sub-view within the Home page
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

    raw_utts  = result["utterances"]
    raw_viols = result["violations"]
    raw_kpi   = result["kpi"]
    raw_themes = result.get("theme_scores", {}) or {}

    # ── Session identifiers ───────────────────────────────────────────────────
    now         = datetime.now()
    session_id  = f"SES-U{int(now.timestamp()) % 10000:04d}"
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
        ts = u.get("timestamp", "") or f"00:{i // 60:02d}:{i % 60:02d}"
        UTTERANCES.append({
            "id":        f"U{i + 1:02d}",
            "time":      ts,
            "speaker":   u["speaker"],
            "text":      u["text"],
            "compliant": not u["violations"],
            "violations": viols,
        })

    # ── VIOLATIONS (flat list) ────────────────────────────────────────────────
    VIOLATIONS = []
    for i, u in enumerate(raw_utts):
        ts = u.get("timestamp", "") or ""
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
    n = max(len(raw_utts), 1)
    penalty = {d: 0.0 for d in ALL_DOMAINS}
    for v in raw_viols:
        d = v.get("domain", "Traffic Organisation")
        if d in penalty:
            penalty[d] += weights.get(v["risk"], 1)
    DOMAIN_SCORES = {
        d: round(max(30.0, 100.0 - (penalty[d] / n * 33.3)), 1)
        for d in ALL_DOMAINS
    }

    # ── THEME_SCORES ──────────────────────────────────────────────────────────
    ALL_THEMES = [
        "Message Structure", "Message Markers", "Sentence Structure",
        "Unrecommended Practices", "Prowords & Preventing Ambiguity",
        "Communication Codes", "Communication Style",
    ]
    THEME_SCORES = {
        t: (raw_themes[t] if raw_themes.get(t) is not None else 100.0)
        for t in ALL_THEMES
    }

    # ── HEATMAP_DATA ──────────────────────────────────────────────────────────
    DOMAIN_ABBREV = {
        "Traffic Organisation":      "Traffic Org.",
        "Navigational Assistance":   "Nav. Assistance",
        "Port Operations":           "Port Ops.",
        "Emergency Response":        "Emergency Resp.",
        "Coordinated SAR Operations":"SAR Ops.",
    }
    try:
        from analysis.smcp_checker import RULES
        exercisable = {(r["theme"], r["domain"]) for r in RULES}
    except Exception:
        exercisable = set()

    matrix = []
    for theme in ALL_THEMES:
        row = []
        for domain in ALL_DOMAINS:
            if (theme, domain) not in exercisable:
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
    cr = raw_kpi["compliance_rate"]
    domains_hit = len({v["domain"] for v in raw_viols})
    KPI_SUMMARY = {
        "compliance_rate":     cr,
        "compliance_delta":    "Uploaded session",
        "compliance_dir":      "up" if cr >= 80 else "down",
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
        # Five master metrics (derived from theme/domain scores)
        "FA": THEME_SCORES.get("Message Structure", 80.0),
        "IA": THEME_SCORES.get("Message Markers", 80.0),
        "UQ": THEME_SCORES.get("Unrecommended Practices", 88.0),
        "LC": THEME_SCORES.get("Sentence Structure", 80.0),
        "CA": round(sum(DOMAIN_SCORES.values()) / len(DOMAIN_SCORES), 1),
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
        "duration_min": len(raw_utts),
        "start_time":   (raw_utts[0].get("timestamp", "00:00:00")
                         if raw_utts else "00:00:00"),
    }

    # ── SESSION_TREND (append to historical base, replace last slot) ───────────
    SESSION_TREND = list(_SAMPLE_SESSION_TREND[:-1]) + [{
        "session":    session_id,
        "date":       session_date,
        "compliance": cr,
        "critical":   raw_kpi["critical_violations"],
        "high":       raw_kpi["high_violations"],
        "advisory":   raw_kpi["advisory_violations"],
    }]

    # ── THEME_TREND ───────────────────────────────────────────────────────────
    THEME_TREND = list(_SAMPLE_THEME_TREND[:-1]) + [
        {"session": session_id, **THEME_SCORES}
    ]

    # ── DOMAIN_TREND ─────────────────────────────────────────────────────────
    DOMAIN_TREND = list(_SAMPLE_DOMAIN_TREND[:-1]) + [
        {"session": session_id, "date": session_date, **DOMAIN_SCORES}
    ]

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
    prev_compliance = _SAMPLE_SESSION_TREND[-1]["compliance"]
    risk_order_map  = {"Critical": 0, "High": 1, "Advisory": 2}
    top_gaps = sorted(
        VIOLATION_FREQUENCY,
        key=lambda x: (risk_order_map.get(x["risk"], 3), -x["count"])
    )[:3]
    for g in top_gaps:
        g.setdefault("label", f"{g['theme']} ({g['variable_id']})")

    SCORECARD = {
        "operator":            operator_id,
        "sessions_total":      len(_SAMPLE_SESSION_TREND),
        "sessions_this_month": 1,
        "overall_compliance":  cr,
        "prev_compliance":     prev_compliance,
        "trend_direction":     "up" if cr >= prev_compliance else "down",
        "top_gaps":            top_gaps,
        "metrics": {
            "FA": {"label": "Format Accuracy",        "current": KPI_SUMMARY["FA"], "prev": 76.0},
            "IA": {"label": "Information Accuracy",   "current": KPI_SUMMARY["IA"], "prev": 80.0},
            "UQ": {"label": "Uniqueness",             "current": KPI_SUMMARY["UQ"], "prev": 86.0},
            "LC": {"label": "Logical Coherence",      "current": KPI_SUMMARY["LC"], "prev": 73.0},
            "CA": {"label": "Communication Accuracy", "current": KPI_SUMMARY["CA"], "prev": 78.0},
        },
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
        "V2.7": {
            "module":  "SMCP Module 2 — Message Markers",
            "section": "§2.3 Intention Markers",
            "action":  "Practise prefixing intention statements with INTEND TO / WILL.",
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
            "action":  "Review the list of prohibited colloquialisms. Replace with SMCP-approved equivalents.",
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
        mod = _TRAINING_MODULES.get(vid, {
            "module":  f"SMCP Review — {vf['theme']}",
            "section": f"§ {vid}",
            "action":  f"Review SMCP compliance for {vf['theme']} ({vid}).",
            "est_minutes": 15,
        })
        TRAINING_PLAN.append({
            "variable_id":  vid,
            "label":        f"{vf['theme']} violation ({vid})",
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
            if email in USERS and USERS[email] == password:
                st.session_state.authenticated = True
                st.session_state.current_user  = email
                st.session_state.login_error   = False
                st.session_state.login_mode    = "login"
                st.rerun()
            else:
                st.session_state.login_error = True
                st.rerun()

        html("""
        <div style="display:flex;align-items:center;gap:12px;margin:10px 0;">
            <div style="flex:1;height:1px;background:#e2e8f0;"></div>
            <span style="font-size:0.75rem;color:#94a3b8;font-weight:500;">or</span>
            <div style="flex:1;height:1px;background:#e2e8f0;"></div>
        </div>
        """)

        if st.button("Continue as Guest", use_container_width=True, key="guest_btn"):
            st.session_state.authenticated = True
            st.session_state.current_user  = "Guest"
            st.session_state.login_error   = False
            st.session_state.login_mode    = "login"
            st.rerun()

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
            st.text_input("Email", placeholder="you@example.com", key="reset_email")
            if st.button("Send reset link", type="primary", use_container_width=True, key="send_reset_btn"):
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
            and training purposes within the DigiMar project framework.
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
def render_header():
    ls = st.session_state.get("loaded_session")
    session_id_display = ls["session_id"] if ls else "#SES-0001"
    session_badge_extra = (
        f'<div class="header-badge" style="background:rgba(46,204,113,0.12);border-color:rgba(46,204,113,0.3);">'
        f'<span style="color:#2ecc71;">&#128228; {ls["filename"]}</span>'
        f'</div>'
    ) if ls else ""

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
            <div class="header-badge">Session ID: <span>{session_id_display}</span></div>
            {session_badge_extra}
            <div class="header-badge">
                <span class="pill pill-live">&#9679; Live</span>
            </div>
        </div>
    </div>
    """)


# ═════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═════════════════════════════════════════════════════════════════════════════
NAV_ITEMS = {
    "Home":                     "🏠",
    "Upload Session":           "📤",
    "Session Overview":         "📊",
    "Transcript Viewer":        "📄",
    "Compliance Analysis":      "✅",
    "Analytics":                "📈",
    "Training Recommendations": "🎓",
    "Learning Module":          "📚",
    "Practice Mode":            "🎙️",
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
# 3 of 11 rules (all of "Message Markers": V2.1 question / V2.5 request-advise
# / V2.7 intention) have NO matching content in the Learning Module at all --
# it never covers the QUESTION/REQUEST/ADVISE/INSTRUCTION/INTEND-TO markers.
# That's a real content gap, not a linking bug; flagged explicitly wherever
# this mapping is used rather than silently linking to unrelated material.
RULE_TO_LEARNING_MODULE = {
    "V1.1": 1,     # 1.1 Opening Call Format -- exact match
    "V1.2": 2,     # 1.2 Station Identification -- Both Parties -- exact match
    "V2.1": None,  # gap: no "QUESTION marker" content in the Learning Module
    "V2.5": None,  # gap: no "REQUEST/ADVISE/INFORMATION" marker content
    "V2.7": None,  # gap: no "INTEND TO / WILL" marker content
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
            <div class="sidebar-logo-mark">DigiMar</div>
            <div class="sidebar-logo-sub">SMCP Compliance System</div>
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
            cr  = ls["KPI_SUMMARY"]["compliance_rate"]
            cr_col = "#2ecc71" if cr >= 85 else "#f39c12" if cr >= 70 else "#e74c3c"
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
                f'Compliance: {cr}%</div>'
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
            for rec in history:                         # already newest-first from disk
                rec_cr     = rec["compliance_rate"]
                rec_col    = "#2ecc71" if rec_cr >= 85 else "#f39c12" if rec_cr >= 70 else "#e74c3c"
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
                    f'{rec_cr}%</span>'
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
                        key=f"hist_load_{rec['session_id']}",
                        disabled=bool(is_current),
                        use_container_width=True,
                    ):
                        st.session_state.pending_load_id = rec["session_id"]
                        st.rerun()
                with del_col:
                    if st.button(
                        "🗑",
                        key=f"hist_del_{rec['session_id']}",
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
            st.session_state.authenticated  = False
            st.session_state.gdpr_accepted  = False
            st.session_state.current_user   = None
            st.session_state.loaded_session = None
            st.session_state.session_history = []   # reloaded from disk on next login
            st.session_state.pending_load_id = None
            st.rerun()

    return st.session_state.active_page


# ═════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═════════════════════════════════════════════════════════════════════════════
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
def page_session_overview():
    SESSION_META = _get_sd("SESSION_META")
    UTTERANCES   = _get_sd("UTTERANCES")
    DOMAIN_SCORES = _get_sd("DOMAIN_SCORES")
    k = _get_sd("KPI_SUMMARY")

    html(f"""<div class="page-section-header">
        <div class="section-heading">&#128202; Session Overview</div>
        <div class="section-subtext">
            Real-time compliance summary &mdash;
            {SESSION_META['scenario']} &bull; {SESSION_META['vessel_name']} &bull;
            {SESSION_META['date']}
        </div></div>""")

    kpis = "".join([
        kpi_card("🎯", "Compliance Rate",
                 f"{k['compliance_rate']}%",
                 f"&#9650; {k['compliance_delta']}",
                 k["compliance_dir"], "accent"),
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

    col_a, col_b = st.columns(2)

    with col_a:
        html('<div class="content-card"><div class="content-card-title">Session Timeline</div>')
        _risk_color = {"Critical": "#e74c3c", "High": "#f39c12",
                       "Advisory": "#26a7df", "OK": "#2ecc71"}
        timeline_rows = []
        for utt in UTTERANCES:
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
        fig_tl = go.Figure()
        for risk_tier, color in _risk_color.items():
            sub = df_tl[df_tl["risk"] == risk_tier]
            if sub.empty:
                continue
            fig_tl.add_trace(go.Scatter(
                x=sub["time"],
                y=sub["speaker"],
                mode="markers+text",
                marker=dict(size=14, color=color,
                            line=dict(width=1.5, color="rgba(255,255,255,0.3)")),
                text=sub["label"],
                textposition="top center",
                textfont=dict(size=9, color="#e8edf5"),
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "%{customdata[1]}<br>"
                    "Risk: " + risk_tier + "<extra></extra>"
                ),
                customdata=sub[["time", "excerpt"]].values,
                name=risk_tier,
            ))
        fig_tl.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.03)",
            font=dict(color="#e8edf5", family="Hedvig Letters Sans"),
            height=220,
            margin=dict(l=10, r=10, t=10, b=10),
            xaxis=dict(showgrid=False, color="#4a6480",
                       title="", tickfont=dict(size=10)),
            yaxis=dict(showgrid=False, color="#4a6480",
                       title="", tickfont=dict(size=11)),
            legend=dict(orientation="h", y=-0.25, font=dict(size=10),
                        bgcolor="rgba(0,0,0,0)"),
            showlegend=True,
        )
        st.plotly_chart(fig_tl, use_container_width=True, config={"displayModeBar": False})
        html("</div>")

    with col_b:
        html('<div class="content-card"><div class="content-card-title">IALA V-103 Domain Compliance</div>')
        domains = list(DOMAIN_SCORES.keys())
        scores  = list(DOMAIN_SCORES.values())
        colors  = ["#e74c3c" if s < 60 else "#f39c12" if s < 80 else "#2ecc71"
                   for s in scores]
        fig_dom = go.Figure(go.Bar(
            x=scores,
            y=domains,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{s:.0f}%" for s in scores],
            textposition="outside",
            textfont=dict(color="#e8edf5", size=12),
            hovertemplate="<b>%{y}</b><br>Compliance: %{x:.1f}%<extra></extra>",
        ))
        fig_dom.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.03)",
            font=dict(color="#e8edf5", family="Hedvig Letters Sans"),
            height=220,
            margin=dict(l=10, r=50, t=10, b=10),
            xaxis=dict(range=[0, 115], showgrid=False, visible=False),
            yaxis=dict(showgrid=False, color="#b0c4d8", tickfont=dict(size=10)),
        )
        st.plotly_chart(fig_dom, use_container_width=True, config={"displayModeBar": False})
        html("</div>")


def page_compliance_analysis():
    HEATMAP_DATA = _get_sd("HEATMAP_DATA")
    VIOLATIONS   = _get_sd("VIOLATIONS")

    html("""<div class="page-section-header">
        <div class="section-heading">&#9989; Compliance Analysis</div>
        <div class="section-subtext">SMCP phrase compliance scoring by theme and IALA V-103 domain.</div>
    </div>""")

    col_a, col_b = st.columns([2, 1])

    with col_a:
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
            height=280,
            margin=dict(l=10, r=10, t=10, b=10),
            xaxis=dict(tickfont=dict(size=10), color="#b0c4d8"),
            yaxis=dict(tickfont=dict(size=10), color="#b0c4d8", autorange="reversed"),
        )
        st.plotly_chart(fig_hm, use_container_width=True, config={"displayModeBar": False})
        html("</div>")

    with col_b:
        # 2026-07: replaced the severity donut chart with a ranked gap list.
        # A 3-slice donut (Critical/High/Advisory) only ever shows a coarse
        # count split that a single-line summary already conveys -- it forces
        # a second chart TYPE onto the page without adding information beyond
        # what page_analytics()'s violation-frequency bar chart already shows
        # in more actionable form (which specific variable, not just which
        # risk tier). Consolidating on one visualization vocabulary (ranked
        # list + the red/amber/green heatmap) instead of also maintaining a
        # pie/donut renderer, per the earlier decision to standardize on a
        # small fixed set of chart types rather than one-of-each-kind.
        html('<div class="content-card"><div class="content-card-title">Top Compliance Gaps</div>')
        risk_rank   = {"Critical": 0, "High": 1, "Advisory": 2}
        risk_colors = {"Critical": "#e74c3c", "High": "#f39c12", "Advisory": "#26a7df"}
        risk_icons  = {"Critical": "&#128721;", "High": "&#9888;&#65039;", "Advisory": "&#8505;&#65039;"}
        total_viol  = len(VIOLATIONS)
        vf = _get_sd("VIOLATION_FREQUENCY") or []
        ranked_gaps = sorted(vf, key=lambda x: (risk_rank.get(x["risk"], 3), -x["count"]))[:5]

        html(
            f'<div style="font-size:0.78rem;color:#7a8fa6;margin-bottom:14px;">'
            f'{total_viol} violations detected across {len(vf)} distinct variables</div>'
        )
        if not ranked_gaps:
            html('<div style="padding:20px;text-align:center;color:#7a8fa6;font-size:0.85rem;">No violations recorded.</div>')
        for g in ranked_gaps:
            col = risk_colors.get(g["risk"], "#26a7df")
            pct = round(100 * g["count"] / total_viol, 1) if total_viol else 0.0
            html(
                f'<div style="margin-bottom:10px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">'
                f'<span style="font-size:0.82rem;color:#e8edf5;">{risk_icons.get(g["risk"],"")} '
                f'<b>{g["variable_id"]}</b> &nbsp;{g.get("theme","")}</span>'
                f'<span style="font-size:0.8rem;font-weight:700;color:{col};">{g["count"]}</span>'
                f'</div>'
                f'<div style="background:rgba(255,255,255,0.06);border-radius:4px;height:6px;overflow:hidden;">'
                f'<div style="background:{col};width:{pct}%;height:100%;"></div>'
                f'</div></div>'
            )
        html("</div>")

    html('<div class="content-card"><div class="content-card-title">Violation Detail Table</div>')
    _risk_badge = {
        "Critical": "🔴 Critical",
        "High":     "🟠 High",
        "Advisory": "🔵 Advisory",
    }
    df_viol = pd.DataFrame([
        {
            "Time":        v["time"],
            "Speaker":     v["speaker"],
            "Variable":    v["variable_id"],
            "Theme":       v["theme"],
            "IALA Domain": v["domain"],
            "Risk":        _risk_badge.get(v["risk"], v["risk"]),
            "Issue":       v["description"],
            "Expected SMCP phrase": v.get("expected", ""),
        }
        for v in VIOLATIONS
    ])
    st.dataframe(
        df_viol,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Risk":     st.column_config.TextColumn("Risk",     width="small"),
            "Variable": st.column_config.TextColumn("Var.",     width="small"),
            "Issue":    st.column_config.TextColumn("Issue",    width="large"),
            "Expected SMCP phrase": st.column_config.TextColumn(
                "Expected SMCP phrase", width="large"),
        },
    )
    html("</div>")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — TRANSCRIPT VIEWER
# ═════════════════════════════════════════════════════════════════════════════

def page_transcript_viewer():
    UTTERANCES    = _get_sd("UTTERANCES")
    VIOLATIONS    = _get_sd("VIOLATIONS")
    DOMAIN_SCORES = _get_sd("DOMAIN_SCORES")

    html("""<div class="page-section-header">
        <div class="section-heading">&#128196; Transcript Viewer</div>
        <div class="section-subtext">Annotated VHF transcript with inline SMCP compliance markers.
        Expand any flagged utterance to see the violation detail and correct phrasing.</div>
    </div>""")

    col_filter, col_main = st.columns([1, 3])

    with col_filter:
        html('<div class="content-card"><div class="content-card-title">&#128269; Filters</div>')
        speaker_filter = st.multiselect(
            "Speaker",
            options=list({u["speaker"] for u in UTTERANCES}) or ["VTS", "VESSEL"],
            default=list({u["speaker"] for u in UTTERANCES}) or ["VTS", "VESSEL"],
            key="tv_speaker",
        )
        risk_filter = st.multiselect(
            "Risk tier",
            options=["Critical", "High", "Advisory", "Compliant"],
            default=["Critical", "High", "Advisory", "Compliant"],
            key="tv_risk",
        )
        domain_filter = st.multiselect(
            "IALA Domain",
            options=list(DOMAIN_SCORES.keys()),
            default=list(DOMAIN_SCORES.keys()),
            key="tv_domain",
        )
        html(
            f'<div class="filter-meta">'
            f'{len(UTTERANCES)} utterances &bull; {len(VIOLATIONS)} violations'
            f'</div>'
        )
        html("</div>")

    with col_main:
        html('<div class="content-card"><div class="content-card-title">&#128172; Annotated Transcript</div>')

        _border = {
            "Critical": "#e74c3c", "High": "#f39c12",
            "Advisory": "#26a7df", "OK":   "#2ecc71",
        }
        _bg = {
            "Critical": "rgba(231,76,60,0.08)",
            "High":     "rgba(243,156,18,0.08)",
            "Advisory": "rgba(38,167,223,0.08)",
            "OK":       "rgba(46,204,113,0.04)",
        }
        _badge = {
            "Critical": '<span class="badge badge-critical">&#128680; Critical</span>',
            "High":     '<span class="badge badge-high">&#9888;&#65039; High</span>',
            "Advisory": '<span class="badge badge-advisory">&#8505;&#65039; Advisory</span>',
            "OK":       '<span class="badge badge-ok">&#10003; Compliant</span>',
        }

        for utt in UTTERANCES:
            risk       = utt["violations"][0]["risk"] if utt["violations"] else "OK"
            tier_label = risk if risk != "OK" else "Compliant"

            if utt["speaker"] not in speaker_filter:
                continue
            if tier_label not in risk_filter:
                continue
            domain_match = (
                not utt["violations"]
                or any(v["domain"] in domain_filter for v in utt["violations"])
            )
            if not domain_match:
                continue

            speaker_label = "🛳️ VESSEL" if utt["speaker"] == "VESSEL" else "📡 VTS"

            html(
                f'<div class="transcript-bubble" style="'
                f'border-left:3px solid {_border[risk]};'
                f'background:{_bg[risk]};">'
                f'<div class="bubble-header">'
                f'<span class="bubble-speaker">{speaker_label}</span>'
                f'<span class="bubble-time">{utt["time"]}</span>'
                f'{_badge[risk]}'
                f'</div>'
                f'<div class="bubble-text">{utt["text"]}</div>'
                f'</div>'
            )

            if utt["violations"]:
                for viol in utt["violations"]:
                    with st.expander(
                        f"⚠ {viol['variable_id']} — {viol['theme']}  [{viol['domain']}]",
                        expanded=False,
                    ):
                        st.markdown(f"**Issue:** {viol['description']}")
                        st.markdown(
                            f"**Expected SMCP phrase:**\n> *{viol.get('expected', '—')}*"
                        )
                        st.caption(
                            f"Risk: **{viol['risk']}** &nbsp;|&nbsp; "
                            f"Variable: **{viol['variable_id']}**"
                        )

        html("</div>")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — ANALYTICS
# ═════════════════════════════════════════════════════════════════════════════

def page_analytics():
    SESSION_TREND       = _get_sd("SESSION_TREND")
    THEME_TREND         = _get_sd("THEME_TREND")
    DOMAIN_TREND        = _get_sd("DOMAIN_TREND")
    VIOLATION_FREQUENCY = _get_sd("VIOLATION_FREQUENCY")
    SCORECARD           = _get_sd("SCORECARD")
    THEME_SCORES        = _get_sd("THEME_SCORES")

    html("""<div class="page-section-header">
        <div class="section-heading">&#128200; Analytics</div>
        <div class="section-subtext">Longitudinal compliance trends, operator scorecard, and violation pattern analysis across all sessions.</div>
    </div>""")

    with st.container():
        st.markdown('<div class="page-container">', unsafe_allow_html=True)

        sc = SCORECARD
        delta_pct  = sc["overall_compliance"] - sc["prev_compliance"]
        delta_sign = "+" if delta_pct >= 0 else ""
        trend_icon  = "▲" if delta_pct >= 0 else "▼"
        trend_color = "#2ecc71" if delta_pct >= 0 else "#e74c3c"

        def metric_ring(key, data):
            pct  = data["current"]
            prev = data["prev"]
            d    = pct - prev
            d_str = ("+" if d >= 0 else "") + f"{d:.1f}"
            d_col = "#2ecc71" if d >= 0 else "#e74c3c"
            circ = 175.9
            dash = circ * pct / 100
            gap  = circ - dash
            return (
                f'<div style="text-align:center;min-width:90px;">'
                f'<svg width="72" height="72" viewBox="0 0 72 72">'
                f'<circle cx="36" cy="36" r="28" fill="none" stroke="rgba(255,255,255,0.07)" stroke-width="6"/>'
                f'<circle cx="36" cy="36" r="28" fill="none" stroke="#26a7df" stroke-width="6"'
                f' stroke-dasharray="{dash:.1f} {gap:.1f}" stroke-linecap="round"'
                f' transform="rotate(-90 36 36)"/>'
                f'<text x="36" y="40" text-anchor="middle" fill="#ffffff"'
                f' font-size="13" font-weight="700" font-family="Hedvig Letters Sans,sans-serif">'
                f'{pct:.0f}%</text>'
                f'</svg>'
                f'<div style="font-size:0.68rem;color:#7a8fa6;margin-top:3px;text-transform:uppercase;letter-spacing:0.5px;">{key}</div>'
                f'<div style="font-size:0.7rem;color:{d_col};margin-top:1px;">{d_str}%</div>'
                f'</div>'
            )

        rings_html = "".join(metric_ring(k, v) for k, v in sc["metrics"].items())

        gaps_html = ""
        risk_colors = {"Critical": "#e74c3c", "High": "#f39c12", "Advisory": "#26a7df"}
        for g in sc["top_gaps"]:
            col = risk_colors.get(g["risk"], "#7a8fa6")
            gaps_html += (
                f'<div style="display:flex;align-items:center;gap:10px;'
                f'padding:9px 12px;border-radius:8px;background:rgba(255,255,255,0.04);'
                f'border-left:3px solid {col};margin-bottom:7px;">'
                f'<span style="font-size:0.82rem;color:#e8edf5;flex:1;">{g.get("label", g["variable_id"])}</span>'
                f'<span style="font-size:0.75rem;color:#7a8fa6;">{g["count"]}x</span>'
                f'<span class="badge badge-{g["risk"].lower()}">{g["risk"]}</span>'
                f'</div>'
            )

        html(
            f'<div class="content-card" style="margin:0 36px 24px;">'
            f'<div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:24px;">'
            f'<div style="flex:1;min-width:200px;">'
            f'<div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Operator Scorecard</div>'
            f'<div style="font-size:1.15rem;font-weight:700;color:#ffffff;margin-bottom:2px;">{sc["operator"]}</div>'
            f'<div style="font-size:0.78rem;color:#4a6480;margin-bottom:18px;">'
            f'{sc["sessions_total"]} sessions total &nbsp;&middot;&nbsp; {sc["sessions_this_month"]} this month'
            f'</div>'
            f'<div style="font-size:3rem;font-weight:800;color:#ffffff;line-height:1;">'
            f'{sc["overall_compliance"]:.1f}<span style="font-size:1.4rem;color:#7a8fa6;">%</span>'
            f'</div>'
            f'<div style="font-size:0.82rem;color:{trend_color};margin-top:6px;">'
            f'{trend_icon} {delta_sign}{delta_pct:.1f}% vs previous session'
            f'</div>'
            f'</div>'
            f'<div style="flex:2;min-width:300px;">'
            f'<div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:12px;">Master Metrics (current vs prev)</div>'
            f'<div style="display:flex;gap:12px;flex-wrap:wrap;">{rings_html}</div>'
            f'</div>'
            f'<div style="flex:1.5;min-width:240px;">'
            f'<div style="font-size:0.7rem;color:#7a8fa6;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:12px;">Top 3 Recurring Gaps</div>'
            f'{gaps_html}'
            f'</div>'
            f'</div>'
            f'</div>'
        )

        col1, col2 = st.columns([3, 2])

        with col1:
            df_trend = pd.DataFrame(SESSION_TREND)
            fig_trend = go.Figure()
            fig_trend.add_trace(go.Scatter(
                x=df_trend["date"], y=df_trend["compliance"],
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

        with col2:
            if VIOLATION_FREQUENCY:
                df_vf = pd.DataFrame(VIOLATION_FREQUENCY).sort_values("count", ascending=True)
                bar_colors = [
                    "#e74c3c" if r == "Critical" else
                    "#f39c12" if r == "High" else "#26a7df"
                    for r in df_vf["risk"]
                ]
                fig_vf = go.Figure(go.Bar(
                    x=df_vf["count"],
                    y=df_vf["variable_id"],
                    orientation="h",
                    marker_color=bar_colors,
                    text=df_vf["count"],
                    textposition="outside",
                    textfont=dict(size=10, color="#94a3b8"),
                    hovertemplate="<b>%{y}</b><br>%{customdata}<br>Count: %{x}<extra></extra>",
                    customdata=df_vf["theme"],
                ))
                fig_vf.update_layout(
                    title=dict(text="Violation Frequency by Variable",
                               font=dict(size=13, color="#94a3b8"), x=0),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Hedvig Letters Sans, sans-serif", color="#94a3b8"),
                    margin=dict(t=40, b=10, l=0, r=30),
                    xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)",
                               color="#4a6480", tickfont=dict(size=10)),
                    yaxis=dict(showgrid=False, color="#4a6480", tickfont=dict(size=10)),
                    height=300,
                    showlegend=False,
                )
                st.plotly_chart(fig_vf, use_container_width=True,
                                config={"displayModeBar": False})
            else:
                html('<div class="content-card" style="height:300px;display:flex;'
                     'align-items:center;justify-content:center;">'
                     '<span style="color:#4a6480;">No violations recorded</span></div>')

        col3, col4 = st.columns([1, 1])

        with col3:
            themes    = list(THEME_SCORES.keys())
            curr_vals = [THEME_TREND[-1].get(t, 100) for t in themes]
            prev_vals = [THEME_TREND[-2].get(t, 100) for t in themes]
            curr_c = curr_vals + [curr_vals[0]]
            prev_c = prev_vals + [prev_vals[0]]
            themes_c = themes + [themes[0]]

            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=curr_c, theta=themes_c,
                fill="toself",
                fillcolor="rgba(38,167,223,0.15)",
                line=dict(color="#26a7df", width=2),
                name=f"Current ({THEME_TREND[-1]['session']})",
            ))
            fig_radar.add_trace(go.Scatterpolar(
                r=prev_c, theta=themes_c,
                fill="toself",
                fillcolor="rgba(243,156,18,0.10)",
                line=dict(color="#f39c12", width=1.5, dash="dot"),
                name=f"Previous ({THEME_TREND[-2]['session']})",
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
                height=380,
                legend=dict(
                    font=dict(size=10), bgcolor="rgba(0,0,0,0)",
                    orientation="h", yanchor="bottom", y=-0.18,
                    x=0.5, xanchor="center",
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_radar, use_container_width=True,
                            config={"displayModeBar": False})

        with col4:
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
                height=380,
                legend=dict(
                    font=dict(size=9), bgcolor="rgba(0,0,0,0)",
                    orientation="h", yanchor="bottom", y=-0.28,
                    x=0.5, xanchor="center",
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_dom, use_container_width=True,
                            config={"displayModeBar": False})

        st.markdown('</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — TRAINING RECOMMENDATIONS
# ═════════════════════════════════════════════════════════════════════════════

def page_training_recommendations():
    TRAINING_PLAN = _get_sd("TRAINING_PLAN")
    SESSION_META  = _get_sd("SESSION_META")
    KPI_SUMMARY   = _get_sd("KPI_SUMMARY")

    html('<div class="page-section-header">'
         '<div class="section-heading">&#127891; Training Recommendations</div>'
         '<div class="section-subtext">Risk-ranked remediation plan auto-generated from session violations. Critical gaps are addressed first.</div>'
         '</div>')

    with st.container():
        st.markdown('<div class="page-container">', unsafe_allow_html=True)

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

            lm_id = RULE_TO_LEARNING_MODULE.get(entry["variable_id"])
            _, btn_col, _ = st.columns([0.06, 0.4, 0.54])
            with btn_col:
                if lm_id is not None:
                    if st.button(
                        "📖  Open in Learning Module →",
                        key=f"lm_open_{entry['variable_id']}_{entry['priority']}",
                        use_container_width=True,
                    ):
                        st.session_state["lm_deeplink"] = lm_id
                        st.session_state["_nav_goto"] = "📚  Learning Module"
                        st.rerun()
                else:
                    html(
                        '<div style="font-size:0.72rem;color:#94a3b8;padding:4px 2px 12px;">'
                        '&#9888;&#65039; No matching Learning Module content yet for '
                        f'{entry["variable_id"]} &mdash; flagged as a content gap.</div>'
                    )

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

        st.markdown('</div>', unsafe_allow_html=True)


def page_learning_module():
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
        '<div class="page-section-header">'
        '<div class="section-heading">&#128218; Learning Module</div>'
        '<div class="section-subtext">'
        'Full SMCP phrase library, lessons, scenario practice, and quiz &mdash; '
        'DigiMar / Novia UAS &amp; TalTech MSc Maritime Digital Solutions'
        '</div>'
        '</div>'
    )
    st.markdown('<div class="page-container">', unsafe_allow_html=True)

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

    st.markdown('</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — HOME
# ═════════════════════════════════════════════════════════════════════════════

def page_home():
    import os
    import streamlit.components.v1 as components

    fn_map_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', 'OUTPUTS', 'SMCP_Dashboard_Functions.html')
    )

    # ══════════════════════════════════════════════════════════════════════════
    # SUB-VIEW: FUNCTION MAP
    # ══════════════════════════════════════════════════════════════════════════
    if st.session_state.get("home_view") == "map":
        html(
            '<div class="page-section-header">'
            '<div class="section-heading">&#128203; Function Scope Map</div>'
            '<div class="section-subtext">'
            'All planned dashboard functions across 7 scope layers'
            '</div>'
            '</div>'
        )
        st.markdown('<div class="page-container">', unsafe_allow_html=True)

        if st.button("← Back to Home", key="map_back_btn"):
            st.session_state.home_view = "home"
            st.rerun()

        html('<div style="height:18px;"></div>')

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
        return   # ← stop here; sidebar tabs still work normally

    # ══════════════════════════════════════════════════════════════════════════
    # SUB-VIEW: HOME (default)
    # ══════════════════════════════════════════════════════════════════════════
    html(
        '<div class="page-section-header">'
        '<div class="section-heading">&#127968; SMCP Compliance Dashboard</div>'
        '<div class="section-subtext">'
        'DigiMar &nbsp;&middot;&nbsp; Maritime VHF Communication Analysis System'
        '</div>'
        '</div>'
    )
    st.markdown('<div class="page-container">', unsafe_allow_html=True)

    # ── Welcome strip ──────────────────────────────────────────────────────────
    html("""
    <div style="background:rgba(38,167,223,0.07);border:1px solid rgba(38,167,223,0.20);
    border-radius:10px;padding:18px 24px;margin-bottom:28px;line-height:1.7;">
      <div style="font-size:0.95rem;font-weight:700;color:#26a7df;margin-bottom:6px;">
        Welcome to the SMCP Compliance System
      </div>
      <div style="font-size:0.82rem;color:#c8d6e5;">
        Upload maritime VHF transcripts and analyse them against
        <strong style="color:#fff;">IMO Standard Marine Communication Phrases (SMCP)</strong>.
        The system detects violations across 11 rule categories, scores compliance by domain
        and theme, and generates personalised training recommendations.
      </div>
      <div style="margin-top:10px;font-size:0.72rem;color:#4a6480;">
        TalTech MSc Maritime Digital Solutions &nbsp;&middot;&nbsp; IMLA / IMEC Research 2026
        &nbsp;&middot;&nbsp; SpaceTime Technologies Oy
      </div>
    </div>
    """)

    # ── Nav cards ──────────────────────────────────────────────────────────────
    html(
        '<div style="font-size:0.7rem;font-weight:700;color:#7a8fa6;'
        'text-transform:uppercase;letter-spacing:0.9px;margin-bottom:14px;">'
        '&#128196; Navigate to a module'
        '</div>'
    )

    cards = [
        ("📤", "Upload Session",
         "Import CSV, XLSX or DOCX transcripts and run SMCP analysis."),
        ("📊", "Session Overview",
         "KPI tiles, domain scores and utterance compliance timeline."),
        ("📄", "Transcript Viewer",
         "Per-utterance compliance view with violation drill-down."),
        ("✅", "Compliance Analysis",
         "Theme × domain heatmap and full violations table."),
        ("📈", "Analytics",
         "Trend charts, scorecard and violation frequency breakdown."),
        ("🎓", "Training Recommendations",
         "Personalised training module plan based on detected violations."),
    ]

    col1, col2, col3 = st.columns(3)
    col_cycle = [col1, col2, col3]

    for i, (icon, title, desc) in enumerate(cards):
        with col_cycle[i % 3]:
            html(
                f'<div style="background:rgba(255,255,255,0.03);'
                f'border:1px solid rgba(255,255,255,0.08);border-radius:10px;'
                f'padding:16px 18px 6px;margin-bottom:4px;">'
                f'<div style="font-size:1.5rem;margin-bottom:6px;">{icon}</div>'
                f'<div style="font-size:0.82rem;font-weight:700;color:#c8d6e5;'
                f'margin-bottom:4px;">{title}</div>'
                f'<div style="font-size:0.72rem;color:#4a6480;line-height:1.5;'
                f'margin-bottom:10px;">{desc}</div>'
                f'</div>'
            )
            if st.button("Open →", key=f"home_nav_{i}", use_container_width=True):
                st.session_state["_nav_goto"] = f"{icon}  {title}"
                st.rerun()

    # ── Function Scope Map card ────────────────────────────────────────────────
    html(
        '<div style="margin-top:36px;margin-bottom:12px;font-size:0.7rem;font-weight:700;'
        'color:#7a8fa6;text-transform:uppercase;letter-spacing:0.9px;">&#128203; Reference</div>'
    )

    html("""
    <div style="background:rgba(2,62,130,0.35);border:1px solid rgba(38,167,223,0.28);
    border-radius:12px;padding:22px 24px 20px;margin-bottom:10px;">
      <div style="display:flex;align-items:flex-start;gap:18px;">
        <div style="font-size:2.2rem;line-height:1;padding-top:2px;">&#128203;</div>
        <div style="flex:1;">
          <div style="font-size:0.92rem;font-weight:700;color:#fff;margin-bottom:5px;">
            Function Scope Map
          </div>
          <div style="font-size:0.78rem;color:#7a8fa6;line-height:1.6;margin-bottom:14px;">
            Interactive overview of all planned dashboard functions across 7 scope layers.
            Filter by stakeholder or implementation status, or search by keyword.
          </div>
          <div style="display:flex;gap:7px;flex-wrap:wrap;">
            <span style="background:#d6eaf8;color:#1a5276;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">Ingestion</span>
            <span style="background:#d1f2eb;color:#0e6655;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">Detection</span>
            <span style="background:#fadbd8;color:#922b21;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">Risk</span>
            <span style="background:#d2e9f8;color:#154360;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">Visualisation</span>
            <span style="background:#e8d5f5;color:#4a235a;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">Analytics</span>
            <span style="background:#fdebd0;color:#784212;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">Recommendation</span>
            <span style="background:#d5d8dc;color:#283747;font-size:0.65rem;font-weight:700;
            padding:3px 9px;border-radius:20px;letter-spacing:.4px;">User Mgmt</span>
          </div>
        </div>
      </div>
    </div>
    """)

    if st.button("📋  Open Function Map →", key="open_fn_map_btn"):
        st.session_state.home_view = "map"
        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# MAIN ROUTER
# ═════════════════════════════════════════════════════════════════════════════

def main():
    if not st.session_state.authenticated:
        render_login()
        return
    if not st.session_state.gdpr_accepted:
        render_gdpr_banner()
        return

    inject_css()
    render_header()
    page = render_sidebar()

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

    if   page == "Home":                     page_home()
    elif page == "Session Overview":         page_session_overview()
    elif page == "Compliance Analysis":      page_compliance_analysis()
    elif page == "Transcript Viewer":        page_transcript_viewer()
    elif page == "Analytics":               page_analytics()
    elif page == "Training Recommendations": page_training_recommendations()
    elif page == "Learning Module":          page_learning_module()
    elif page == "Upload Session":           page_upload_session()
    elif page == "Practice Mode":            page_practice()


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — PRACTICE MODE
# ═════════════════════════════════════════════════════════════════════════════

def _save_practice_session(sc, role, role_label, history):
    """Build a session_data dict from completed practice exchanges and save it."""
    from analysis.smcp_checker import analyse_utterances as _au
    import datetime

    utterances_raw = [
        {"utterance": rec["user_text"],
         "speaker":   role,
         "timestamp": f"T{rec['step_n']:02d}"}
        for rec in history
    ]
    if not utterances_raw:
        st.session_state["_nav_goto"] = "📊  Session Overview"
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

    # Navigate to Session Overview
    st.session_state["_nav_goto"] = "📊  Session Overview"

    # Reset practice state
    for _k in ["prac_state","prac_scenario","prac_role","prac_step",
               "prac_history","prac_user_steps"]:
        st.session_state.pop(_k, None)


def page_practice():
    """Scripted SMCP practice mode with immediate per-utterance compliance feedback."""
    from smcp_data.scenarios import SCENARIOS, SCENARIO_MAP
    from analysis.smcp_checker import analyse_utterances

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

    html('<div class="page-section-header">'
         '<div class="section-heading">🎙️ Practice Mode</div>'
         '<div class="section-subtext">Simulate a live VHF exchange and get instant '
         'SMCP compliance feedback on every transmission.</div>'
         '</div>')
    st.markdown('<div class="page-container">', unsafe_allow_html=True)

    prac_state = st.session_state.prac_state

    # ══════════════════════════════════════════════════════
    # A.  SETUP SCREEN
    # ══════════════════════════════════════════════════════
    if prac_state == "setup":

        html('<div style="margin:0 36px 14px;">'
             '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
             'text-transform:uppercase;letter-spacing:0.8px;">Step 1 — Choose a Scenario</div>'
             '</div>')

        sc_titles = [s["title"] for s in SCENARIOS]
        sel_title = st.selectbox("Scenario", sc_titles,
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
                'Saving and navigating to Session Overview…</div></div>'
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

    st.markdown('</div>', unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE — UPLOAD SESSION
# ═════════════════════════════════════════════════════════════════════════════

def _format_pill(label: str, color: str, tooltip: str) -> str:
    """Return an HTML pill badge for the file-type legend in the upload page."""
    return (
        f'<span title="{tooltip}" style="display:inline-flex;align-items:center;'
        f'gap:5px;padding:4px 10px;border-radius:20px;font-size:0.7rem;font-weight:700;'
        f'color:#fff;background:{color};letter-spacing:0.4px;cursor:default;">'
        f'{label}</span>'
    )


def page_upload_session():
    import io, csv
    import pandas as pd
    from analysis.smcp_checker import analyse_utterances

    html('<div class="page-section-header">'
         '<div class="section-heading">&#128228; Upload Session</div>'
         '<div class="section-subtext">Upload a transcript or audio file to analyse a new VHF communication session.</div>'
         '</div>')

    st.markdown('<div class="page-container">', unsafe_allow_html=True)

    html('<div style="margin:0 36px 12px;">'
         '<div style="font-size:0.75rem;font-weight:700;color:#94a3b8;'
         'text-transform:uppercase;letter-spacing:0.8px;margin-bottom:10px;">Step 1 — Select File</div>'
         '</div>')

    uploaded = st.file_uploader(
        label="Upload transcript or audio",
        type=["csv", "xlsx", "docx", "wav", "mp3"],
        help="CSV / Excel / Word: analysed immediately. WAV / MP3: routed to chatter.ai ASR.",
        label_visibility="collapsed",
    )

    html(
        '<div style="margin:8px 36px 20px;display:flex;gap:10px;flex-wrap:wrap;">' +
        _format_pill("CSV",       "#2ecc71", "speaker, timestamp, utterance columns") +
        _format_pill("XLSX",      "#26a7df", "Sheet 1: metadata  •  Sheets 2+: thematic exchanges") +
        _format_pill("DOCX",      "#9b59b6", "each paragraph = one utterance") +
        _format_pill("WAV / MP3", "#f39c12", "routed to chatter.ai ASR pipeline") +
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

    if uploaded is None:
        html('<div class="content-card" style="margin:0 36px 24px;text-align:center;padding:40px;">'
             '<div style="font-size:2.5rem;margin-bottom:10px;">&#128228;</div>'
             '<div style="color:#4a6480;font-size:0.9rem;">No file selected yet. '
             'Choose a file above to continue.</div></div>')
        st.markdown('</div>', unsafe_allow_html=True)
        return

    fname = uploaded.name
    ext   = fname.rsplit(".", 1)[-1].lower()

    if ext in ("wav", "mp3"):
        html('<div class="content-card" style="margin:0 36px 24px;border-left:4px solid #f39c12;">'
             '<div style="font-size:0.95rem;font-weight:600;color:#f39c12;margin-bottom:8px;">'
             '&#127908; Audio File — chatter.ai Pipeline</div>'
             '<div style="font-size:0.88rem;color:#c8d6e5;line-height:1.7;">'
             f'<b>{fname}</b> will be transcribed via the <b>chatter.ai</b> ASR pipeline '
             '(Novia UAS). Speaker diarisation, SMCP intent tagging, and navigational '
             'priority scoring are applied before compliance analysis.<br><br>'
             '<span style="color:#7a8fa6;">&#9432; chatter.ai API integration is configured '
             'by your system administrator.</span></div></div>')
        st.markdown('</div>', unsafe_allow_html=True)
        return

    rows, parse_error, sheets = [], None, {}
    session_meta_raw = {}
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
                    sheets.setdefault(current_theme, []).append({"utterance": txt})
            rows = [dict(r, _theme=t) for t, rs in sheets.items() for r in rs]

    except Exception as e:
        parse_error = str(e)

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
        scenario = st.selectbox("Scenario Type", [
            "Port Approach", "Traffic Organisation", "SAR Operations",
            "Pilotage", "Emergency Response", "General VHF Practice"])
        language = st.selectbox("Language", [
            "English", "Finnish", "Estonian", "Swedish", "Other"])
        training_phase = st.selectbox("Training Phase", [
            "Pre-assessment", "Module 1–3", "Module 4–6",
            "Module 7 (Full Scenario)", "Post-assessment"])

    st.markdown("<div style='margin-bottom:14px;'></div>", unsafe_allow_html=True)
    run_analysis = st.button("&#128269;  Analyse Session", key="upload_submit")

    if run_analysis:
        if not operator_id.strip():
            html('<div style="margin:8px 0 12px;padding:10px 14px;border-radius:8px;'
                 'background:rgba(231,76,60,0.1);border:1px solid rgba(231,76,60,0.4);'
                 'color:#e74c3c;font-size:0.85rem;">&#9888; Please enter an Operator ID.</div>')
        else:
            with st.spinner("Analysing session against SMCP variables…"):
                if sheets and len(sheets) > 1:
                    theme_results = {t: analyse_utterances(rs) for t, rs in sheets.items()}
                    all_utts  = [u for r in theme_results.values() for u in r["utterances"]]
                    all_viols = [v for r in theme_results.values() for v in r["violations"]]
                    total_u   = len(all_utts)
                    clean_u   = sum(1 for u in all_utts if not u["violations"])
                    result = {
                        "utterances":  all_utts,
                        "violations":  all_viols,
                        "ts_present":  any(r["ts_present"] for r in theme_results.values()),
                        "ts_sorted":   any(r["ts_sorted"]  for r in theme_results.values()),
                        "theme_results": theme_results,
                        "kpi": {
                            "compliance_rate":     round(clean_u / total_u * 100, 1) if total_u else 0,
                            "total_utterances":    total_u,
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
                    result = analyse_utterances(rows)
                    result["theme_results"] = None

            # ── ★ STORE RESULT IN SESSION STATE ───────────────────────────────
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

            form_meta = {
                "operator_id":  operator_id.strip(),
                "vts_centre":   vts_centre.strip(),
                "session_date": session_date,
                "scenario":     scenario,
                "language":     language,
                "training_phase": training_phase,
            }

            session_data = _build_session_data(result_for_build, form_meta, fname)

            # Save as the active loaded session
            st.session_state.loaded_session = session_data

            # ── Persist to disk (survives logout/refresh) ─────────────────────
            session_store.save_session(session_data)

            # ── Sync in-memory history from the updated disk index ────────────
            st.session_state.session_history = session_store.load_history()
            # ── Auto-navigate to Session Overview ─────────────────
            st.session_state["_nav_goto"] = "📊  Session Overview"
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
