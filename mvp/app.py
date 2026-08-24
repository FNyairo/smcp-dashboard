"""
SMCP Compliance Dashboard — MVP
================================
A minimal, 4-page Streamlit demo of the SMCP compliance detector.

This version calls the REAL evaluated detection engine — now extracted
into the standalone package smcp_analysis/ at the project root
(Two-Increment Plan, Increment 1) — the same code that produced
dashboard/eval_results_real_after_fix.csv against the 2,238-turn annotated
corpus. It then filters the engine's output down to the 5 variables scoped
for this MVP (see SMCP_Dashboard_MVP_Scope.md — Core + Borderline; expanded
from 3 to 5 on 2026-07-11, HANDOVER.md §5 item 2, no new engineering, both
rules were already implemented and evaluated):

    Core (ship as-is):
    V1.1  Identification    F1 0.995  risk = Critical
    V2.1  QUESTION marker   F1 0.791  risk = High
    V4.3  Contractions      F1 0.972  risk = Advisory

    Borderline (included, reported honestly — see SMCP_Dashboard_MVP_Scope.md
    for why these numbers are weak and what "borderline" means here):
    V4.2  No colloquial expressions   F1 0.264  risk = Advisory
    V3.1  Transmission <= 40 words    F1 0.226  risk = High

NEW in Increment 1: every analysed session is PERSISTED — to Supabase
Postgres (EU) when SUPABASE_URL / SUPABASE_KEY are configured in
.streamlit/secrets.toml or the environment, otherwise to a local SQLite
file (smcp_sessions.db at the project root) so the MVP is testable
offline today. A Session History page lists everything saved.

Everything else (the other 6 implemented rules, the other 28 corpus
variables, semantic matching, real audio transcription, auth, hosting)
is intentionally NOT surfaced here.

HOW TO RUN
----------
    pip install streamlit requests pandas plotly
    streamlit run mvp/app.py

(pandas/plotly added 2026-07-11 for the borrowed Violation Detail Table and
Session Timeline chart — see HANDOVER.md §5 item 3.)

This file must live in the `mvp/` folder alongside the rest of the SMCP
Dashboard project, since it imports the smcp_analysis/ package from the
project root.
"""

import io
import csv
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# ═════════════════════════════════════════════════════════════════════════
# IMPORT THE REAL EVALUATED ENGINE (standalone package, Increment 1)
# ═════════════════════════════════════════════════════════════════════════

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

try:
    # Increment 1: engine + storage now live in the standalone package
    # smcp_analysis/ at the project root (dashboard/analysis/smcp_checker.py
    # is a backward-compatible shim importing from the same place).
    import smcp_analysis
    from smcp_analysis import RULES, analyse_utterances
    from smcp_analysis.storage import SessionStore, StorageError, pseudonymize_operator_id
    from smcp_analysis import auth as smcp_auth
    # 2026-07-11 (HANDOVER.md §5 item 3): same plain-text speaker-label
    # parser dashboard/app.py uses, shared via smcp_analysis/text_parsing.py
    # so the two apps don't maintain two copies of the same regex.
    from smcp_analysis.text_parsing import split_speaker_label
except ImportError as exc:  # pragma: no cover
    st.set_page_config(page_title="SMCP Compliance Dashboard — Error")
    st.error(
        "Could not import the real detection engine from "
        f"`{_PROJECT_ROOT / 'smcp_analysis'}`.\n\n"
        "This app expects to live in `mvp/app.py`, as a sibling of the "
        "`smcp_analysis/` package at the project root.\n\n"
        f"Import error: {exc}"
    )
    st.stop()

_RULES_BY_ID = {r["variable_id"]: r for r in RULES}


# ═════════════════════════════════════════════════════════════════════════
# PERSISTENCE — Supabase (EU) when configured, local SQLite otherwise
# ═════════════════════════════════════════════════════════════════════════

@st.cache_resource
def get_store() -> SessionStore:
    """One SessionStore per server process.

    Credentials come from .streamlit/secrets.toml (SUPABASE_URL /
    SUPABASE_KEY — see .streamlit/secrets.toml.example) or from the
    environment. Without them the store transparently falls back to a
    local SQLite file, so the MVP is fully testable offline.
    """
    url, key = _supabase_creds()
    return SessionStore(supabase_url=url, supabase_key=key)


def _supabase_creds() -> tuple[str | None, str | None]:
    """(SUPABASE_URL, SUPABASE_KEY) from secrets.toml, or (None, None)."""
    try:
        return st.secrets.get("SUPABASE_URL"), st.secrets.get("SUPABASE_KEY")
    except Exception:  # no secrets file — env vars / fallback still apply
        return None, None


# ═════════════════════════════════════════════════════════════════════════
# CONFIG — MVP scope: 3 core rules + 2 scope-approved borderline rules
# (SMCP_Dashboard_MVP_Scope.md; expanded from 3 to 5 on 2026-07-11 per
# HANDOVER.md §5 item 2 — both borderline rules were already implemented
# and evaluated, this just un-hides them from the MVP's filtered view)
# ═════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="SMCP Compliance Dashboard",
    page_icon="🚢",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Confidence % shown to the user is the REAL evaluation F1 for this rule,
# measured against the 2,238-turn annotated corpus
# (dashboard/eval_results_real_after_fix.csv). This is a corpus-level number,
# not a live per-utterance confidence score.
#
# V4.2 (0.264) and V3.1 (0.226) are the "borderline" tier from
# SMCP_Dashboard_MVP_Scope.md — included and reported honestly, not polished
# further. Their confidence numbers are genuinely weak; the UI does not hide
# that (see render_risk_bar, which shows this same number to the user).
#
# ⚠ STALE AS OF 2026-07-27 — V4.2 ONLY. The V4.2 rule was corrected that day
# (it was missing forms-of-politeness, which are 98.7% of its gold signal —
# see smcp_analysis/checker.py). On the 397-turn maritime_vhf_corpus.xlsx its
# F1 went 0.206 -> 0.930. The 26.4 below is the OLD rule's number on the FULL
# 2,238-turn corpus, so it is neither the old-corpus-new-rule figure nor the
# new-corpus figure — it simply predates the fix.
#
# It is deliberately NOT overwritten with the 397-turn number: mixing a
# subset-corpus figure into a table whose every other entry is a full-corpus
# figure would be worse than leaving it visibly stale. Correct fix: re-run
# dashboard/eval_harness_real.py against maritime_vhf_corpus_full.xlsx once
# that file is available, then update BOTH V4.2 and V2.7 here from the same
# source. Tracked in HANDOVER.md §5.
F1_PCT = {"V1.1": 99.5, "V2.1": 79.1, "V4.3": 97.2, "V4.2": 26.4, "V3.1": 22.6}

SHORT_NAME = {
    "V1.1": "Identification", "V2.1": "QUESTION Marker", "V4.3": "Contractions",
    "V4.2": "Colloquial Expressions", "V3.1": "Transmission Length",
}

MODULE_MAP = {
    "V1.1": "Module 1: Vessel Identification & Initial Contact",
    "V2.1": "Module 2: Message Markers",
    "V4.3": "Module 4: Standard Phraseology & Avoiding Ambiguity",
    "V4.2": "Module 4: Standard Phraseology & Avoiding Ambiguity",
    "V3.1": "Module 3: Sentence Structure",
}

RISK_COLORS = {"CRITICAL": "#e63946", "HIGH": "#f4a300", "ADVISORY": "#ffd60a"}
RISK_RANK = {"Critical": 0, "High": 1, "Advisory": 2}

# Ordered Critical -> High -> Advisory using the REAL risk tier from RULES,
# not an assumed one.
MVP_RULE_IDS = sorted(
    ["V1.1", "V2.1", "V4.3", "V4.2", "V3.1"],
    key=lambda rid: RISK_RANK[_RULES_BY_ID[rid]["risk"]],
)

SAMPLE_AUDIO_TRANSCRIPT = """Maya VTS: Vessel Horizon, do you copy?
Vessel Horizon: Yes, we copy fine.
Maya VTS: What's your ETA to the anchorage?
Vessel Horizon: We'll be there in twenty minutes.
Vessel Horizon: I don't have the updated pilot schedule, can you confirm?
Maya VTS: QUESTION — confirm your current speed and heading.
Vessel Horizon: Speed one two knots, heading two seven zero.
"""


# ═════════════════════════════════════════════════════════════════════════
# THEME
# ═════════════════════════════════════════════════════════════════════════

def inject_theme():
    st.markdown(
        """
        <style>
        .stApp { background-color: #0a1628; }
        h1, h2, h3, h4, p, span, label, li { color: #e0f2fe !important; }
        .stButton>button {
            background-color: #00b4d8; color: #0a1628; border: none;
            border-radius: 8px; font-weight: 700; padding: 0.6rem 1.4rem;
        }
        .stButton>button:hover { background-color: #48cae4; color: #0a1628; }
        .smcp-card {
            background-color: #10233d; border: 1px solid #1d3a5f;
            border-radius: 12px; padding: 1.1rem 1.3rem; margin-bottom: 0.8rem;
        }
        .smcp-subtitle { color: #93c5e6; font-size: 1.05rem; }
        .smcp-gauge-label { text-align:center; color:#93c5e6; margin-top:0.4rem; }
        .smcp-rec-card {
            background-color: #10233d; border-left: 4px solid #00b4d8;
            border-radius: 8px; padding: 1rem 1.3rem; margin-bottom: 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_gauge(pct: float):
    deg = round(pct * 3.6, 1)
    st.markdown(
        f"""
        <div style="width:180px;height:180px;border-radius:50%;margin:0 auto;
             background:conic-gradient(#00b4d8 {deg}deg, #1d3a5f 0deg);
             display:flex;align-items:center;justify-content:center;">
          <div style="width:142px;height:142px;border-radius:50%;background:#0a1628;
               display:flex;align-items:center;justify-content:center;">
            <span style="font-size:40px;font-weight:800;color:#00b4d8;">{pct:.0f}%</span>
          </div>
        </div>
        <p class="smcp-gauge-label">Compliance Rate</p>
        """,
        unsafe_allow_html=True,
    )


def render_risk_bar(rule_id: str, count: int, max_count: int):
    risk = _RULES_BY_ID[rule_id]["risk"]           # "Critical" | "High" | "Advisory"
    color = RISK_COLORS[risk.upper()]
    confidence_pct = F1_PCT[rule_id]
    width_pct = 6 if max_count == 0 else max(6, round((count / max_count) * 100))
    st.markdown(
        f"""
        <div style="margin-bottom:0.9rem;">
          <div style="display:flex;justify-content:space-between;font-size:0.9rem;">
            <span style="font-weight:700;color:{color} !important;">
              {risk.upper()} · {SHORT_NAME[rule_id]}
            </span>
            <span>{count} &nbsp;·&nbsp; Detection confidence {confidence_pct:.1f}%</span>
          </div>
          <div style="background:#1d3a5f;border-radius:6px;height:14px;overflow:hidden;">
            <div style="background:{color};width:{width_pct}%;height:100%;"></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# 2026-07-11 (HANDOVER.md §5 item 3): Session Timeline chart and Violation
# Detail Table, borrowed from dashboard/app.py's This Session tab
# (_render_session_report_this_session). This is the MVP's first chart-based
# visual — everything else on this page is HTML/CSS. Kept as two small,
# self-contained functions rather than the dashboard's inline styling so
# they're easy to remove again if that turns out to break the MVP's
# deliberately minimal feel.

_TIMELINE_RISK_COLOR = {
    "Critical": "#e63946", "High": "#f4a300", "Advisory": "#ffd60a", "OK": "#2ecc71",
}


def render_session_timeline(utterances: list[dict]):
    """Plot each utterance as a point coloured by its worst MVP-scope risk
    tier. X-axis uses the utterance's timestamp when the input had one (e.g.
    CSV upload); typed/pasted transcripts have no real clock time, so those
    fall back to utterance order (#1, #2, ...) instead of a blank axis.
    """
    if not utterances:
        return
    rows = []
    for u in utterances:
        risk = u["violations"][0]["risk"] if u["violations"] else "OK"
        label = u["violations"][0]["variable_id"] if u["violations"] else "✓"
        x = u.get("timestamp") or f"#{u['id']}"
        rows.append({
            "x": x, "speaker": u["speaker"], "risk": risk,
            "label": label,
            "excerpt": u["text"][:60] + ("…" if len(u["text"]) > 60 else ""),
        })
    df_tl = pd.DataFrame(rows)
    fig = go.Figure()
    for risk_tier, color in _TIMELINE_RISK_COLOR.items():
        sub = df_tl[df_tl["risk"] == risk_tier]
        if sub.empty:
            continue
        fig.add_trace(go.Scatter(
            x=sub["x"], y=sub["speaker"], mode="markers+text",
            marker=dict(size=13, color=color,
                        line=dict(width=1.5, color="rgba(255,255,255,0.3)")),
            text=sub["label"], textposition="top center",
            textfont=dict(size=9, color="#e0f2fe"),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
                          "Risk: " + risk_tier + "<extra></extra>",
            customdata=sub[["x", "excerpt"]].values,
            name=risk_tier,
        ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.03)",
        font=dict(color="#e0f2fe"),
        height=220,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(showgrid=False, color="#93c5e6", tickfont=dict(size=10)),
        yaxis=dict(showgrid=False, color="#93c5e6", tickfont=dict(size=11)),
        legend=dict(orientation="h", y=-0.3, font=dict(size=10), bgcolor="rgba(0,0,0,0)"),
    )
    st.markdown("**Session Timeline**")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_violation_table(violations: list[dict], utterances: list[dict]):
    """Full violation detail table (borrowed from dashboard/app.py's
    Violation Detail Table) — one row per flagged utterance, MVP-scope
    violations only.

    The real engine's violation records (smcp_analysis/checker.py) carry
    utterance_id but not speaker/timestamp directly, unlike the dashboard's
    mock sample_session data — so speaker/timestamp are joined back in here
    from the parent utterances list.
    """
    if not violations:
        return
    by_id = {u["id"]: u for u in utterances}
    risk_badge = {"Critical": "🔴 Critical", "High": "🟠 High", "Advisory": "🔵 Advisory"}
    df_v = pd.DataFrame([
        {
            "Speaker":  by_id.get(v["utterance_id"], {}).get("speaker", ""),
            "Time":     by_id.get(v["utterance_id"], {}).get("timestamp", ""),
            "Variable": v["variable_id"],
            "Risk":     risk_badge.get(v["risk"], v["risk"]),
            "Issue":    v["description"],
            "Expected SMCP phrase": v.get("expected_smcp", ""),
            "Excerpt":  v.get("text_excerpt", ""),
        }
        for v in violations
    ])
    st.markdown("**Violation Detail Table**")
    st.dataframe(df_v, use_container_width=True, hide_index=True)


# ═════════════════════════════════════════════════════════════════════════
# ANALYSIS — real engine (smcp_analysis.analyse_utterances), MVP-filtered
# ═════════════════════════════════════════════════════════════════════════

def _analyze_rows(rows: list[dict]) -> dict | None:
    """Shared core of analyze_transcript() / analyze_csv_rows(): run the REAL
    engine on already-parsed utterance rows, then filter its output to the 5
    variables scoped for this MVP (V1.1, V2.1, V4.3, V4.2, V3.1).

    Both the "Paste Text" tab and the "Upload CSV" tab (2026-07-11,
    HANDOVER.md §5 item 3) funnel into this one function so there is a
    single place the MVP-scope filter is applied.
    """
    if not rows:
        return None

    engine_result = analyse_utterances(rows)  # real engine, all 11 rules

    mvp_utterances = []
    all_violations = []
    for u in engine_result["utterances"]:
        filtered = [v for v in u["violations"] if v["variable_id"] in MVP_RULE_IDS]
        mvp_utterances.append({**u, "violations": filtered})
        all_violations.extend(filtered)

    total = len(mvp_utterances)
    clean = sum(1 for u in mvp_utterances if not u["violations"])
    clean_turn_rate = round((clean / total) * 100, 1) if total else 0.0

    # 2026-08-24: match the main dashboard — headline is the graded check-level
    # rate, not the all-or-nothing per-turn one. The engine reports checks over
    # all 11 rules, so rescale to the MVP's frozen 5-rule scope: only rules in
    # MVP_RULE_IDS that actually ran count toward the denominator here.
    mvp_checks_run = 0
    for u in engine_result["utterances"]:
        for rule in RULES:
            if rule["variable_id"] not in MVP_RULE_IDS:
                continue
            if "only_if" in rule and not rule["only_if"](u["text"]):
                continue
            mvp_checks_run += 1
    mvp_checks_failed = len(all_violations)
    mvp_checks_passed = mvp_checks_run - mvp_checks_failed
    compliance_rate = (round(mvp_checks_passed / mvp_checks_run * 100, 1)
                       if mvp_checks_run else 0.0)

    counts = {rid: 0 for rid in MVP_RULE_IDS}
    for v in all_violations:
        counts[v["variable_id"]] += 1

    return {
        "utterances": mvp_utterances,
        "violations": all_violations,
        "counts": counts,
        "total_utterances": total,
        "compliance_rate": compliance_rate,      # graded — the headline
        "clean_turn_rate": clean_turn_rate,      # strict — turns with no flag
        "clean_utterances": clean,
        "checks_run": mvp_checks_run,
        "checks_passed": mvp_checks_passed,
        "checks_failed": mvp_checks_failed,
    }


def analyze_transcript(raw_text: str) -> dict | None:
    """Parse pasted VHF dialogue text into rows, then run _analyze_rows().

    One utterance per non-empty line. Lines may optionally be formatted as
    "Speaker: utterance text" or "Speaker - utterance text" (the same
    split_speaker_label() convention dashboard/app.py uses for its DOCX
    upload — 2026-07-11, HANDOVER.md §5 item 3) — if no label is recognised
    the whole line is treated as the utterance with an "Unknown" speaker.
    """
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    rows = []
    for line in lines:
        speaker, content = split_speaker_label(line)
        if not speaker:
            speaker, content = "Unknown", line
        if content:
            rows.append({"speaker": speaker, "utterance": content})
    return _analyze_rows(rows)


def analyze_csv_rows(rows: list[dict]) -> dict | None:
    """Borrowed from dashboard/app.py's page_upload_session() CSV branch
    (2026-07-11, HANDOVER.md §5 item 3) — same speaker/timestamp/utterance
    column convention, same empty-speaker fallback via split_speaker_label().

    Expected columns (case-insensitive): speaker, timestamp (or time/ts),
    utterance (or text/message/transcript). Only utterance is required —
    analyse_utterances() itself accepts any of those four text-field names
    and treats a missing speaker/timestamp as blank.
    """
    for r in rows:
        if not str(r.get("speaker", "")).strip():
            utt_key = next(
                (k for k in ("utterance", "text", "message", "transcript") if r.get(k)),
                None,
            )
            if utt_key:
                sp, utt = split_speaker_label(str(r[utt_key]))
                if sp:
                    r["speaker"] = sp
                    r[utt_key] = utt
    return _analyze_rows(rows)


# ═════════════════════════════════════════════════════════════════════════
# NAVIGATION HELPERS
# ═════════════════════════════════════════════════════════════════════════

def goto(page: str):
    st.session_state["page"] = page
    st.rerun()


def init_state():
    st.session_state.setdefault("page", "home")
    st.session_state.setdefault("analysis", None)
    st.session_state.setdefault("used_audio_sample", False)
    st.session_state.setdefault("last_saved", None)
    st.session_state.setdefault("auth_user", None)     # smcp_auth.AuthUser | None
    st.session_state.setdefault("gdpr_consent", False)
    st.session_state.setdefault("login_error", None)
    # 2026-07-11: "Clear" buttons for the CSV/audio uploaders (see
    # page_analyze). st.file_uploader can't be emptied by assigning to its
    # session_state key directly, so each Clear button instead bumps a
    # generation counter that's baked into the uploader's key -- a new key
    # makes Streamlit mount a fresh, empty uploader widget.
    st.session_state.setdefault("csv_key_gen", 0)
    st.session_state.setdefault("audio_key_gen", 0)


# ═════════════════════════════════════════════════════════════════════════
# LOGIN + GDPR CONSENT (Increment 1, step 7 — real auth, instructor/cadet)
# ═════════════════════════════════════════════════════════════════════════
# No public signup: an instructor creates each account in the Supabase
# Auth dashboard, then registers its role with one SQL insert. See
# smcp_analysis/auth.py for the exact steps.

def render_login():
    st.markdown("<h2 style='text-align:center;'>🚢 SMCP Compliance Dashboard</h2>",
                unsafe_allow_html=True)
    st.markdown("<p class='smcp-subtitle' style='text-align:center;'>Sign in with "
                "the account your instructor created for you.</p>",
                unsafe_allow_html=True)
    st.write("")

    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", key="login_password", type="password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)

        if submitted:
            url, key = _supabase_creds()
            try:
                user = smcp_auth.sign_in(url, key, email.strip(), password)
                st.session_state["auth_user"] = user
                st.session_state["login_error"] = None
                st.rerun()
            except smcp_auth.AuthError as exc:
                st.session_state["login_error"] = str(exc)

        if st.session_state.get("login_error"):
            st.error(st.session_state["login_error"])

        st.caption("No account? Ask your instructor to create one for you — "
                   "self-signup is disabled for this pilot.")


def render_gdpr_banner():
    st.markdown("## Data Processing Consent")
    st.markdown(
        "This system processes operator communication data in accordance "
        "with EU GDPR. Your operator identifier is one-way pseudonymized "
        "before it is stored — no raw name or callsign is ever saved. "
        "Transcripts and detected deviations are stored to give you and "
        "your instructor a training history.\n\n"
        "By continuing you confirm consent under GDPR Art. 6(1)(a)."
    )
    if st.button("I consent — continue", use_container_width=True):
        st.session_state["gdpr_consent"] = True
        st.rerun()


def render_user_bar():
    user = st.session_state.get("auth_user")
    if not user:
        return
    c1, c2 = st.columns([4, 1])
    with c1:
        label = user.display_name or user.email
        st.caption(f"Signed in as **{label}** · role: **{user.role}**")
    with c2:
        if st.button("Log out", key="logout_btn"):
            st.session_state["auth_user"] = None
            st.session_state["gdpr_consent"] = False
            goto("home")


# ═════════════════════════════════════════════════════════════════════════
# PAGE 1 — HOME / LANDING
# ═════════════════════════════════════════════════════════════════════════

def page_home():
    render_user_bar()
    st.markdown("<h1 style='text-align:center;'>🚢 SMCP Compliance Dashboard</h1>",
                unsafe_allow_html=True)
    st.markdown(
        "<p class='smcp-subtitle' style='text-align:center;'>"
        "Upload VHF communication logs and instantly receive SMCP compliance "
        "scores and training recommendations.</p>",
        unsafe_allow_html=True,
    )
    st.write("")

    c1, c2, c3 = st.columns(3)
    for col, icon, title, body in [
        (c1, "📤", "Upload Session", "Upload or paste VHF communication logs."),
        (c2, "📊", "View Analysis", "Get compliance rates and risk distribution."),
        (c3, "📝", "Get Recommendations", "Generate training suggestions based on analysis."),
    ]:
        with col:
            st.markdown(
                f"<div class='smcp-card'><h4>{icon} {title}</h4>"
                f"<p style='font-size:0.9rem;'>{body}</p></div>",
                unsafe_allow_html=True,
            )

    st.write("")
    _, b1, b2, _ = st.columns([1, 2, 2, 1])
    with b1:
        if st.button("Get Started →", use_container_width=True):
            goto("analyze")
    with b2:
        if st.button("📚 Session History", use_container_width=True):
            goto("history")

    store = get_store()
    st.caption(f"Storage: {store.notes}")


# ═════════════════════════════════════════════════════════════════════════
# PAGE 2 — LOAD & ANALYZE
# ═════════════════════════════════════════════════════════════════════════
# 2026-07-11: "Clear" / "start over" callbacks for each input tab. Each one
# also wipes any currently-displayed analysis, since leaving old results on
# screen after the user asked to clear their input would be confusing.

def _clear_pasted_text():
    st.session_state["pasted_text"] = ""
    st.session_state["analysis"] = None
    st.session_state["last_saved"] = None


def _clear_csv_upload():
    st.session_state["csv_key_gen"] += 1   # forces a fresh, empty uploader
    st.session_state["analysis"] = None
    st.session_state["last_saved"] = None


def _clear_audio_upload():
    st.session_state["audio_key_gen"] += 1  # forces a fresh, empty uploader
    st.session_state["analysis"] = None
    st.session_state["last_saved"] = None


def page_analyze():
    st.markdown("## 📤 Load & Analyze")

    st.text_input(
        "Operator ID (optional)",
        key="operator_id_raw",
        placeholder="e.g. cadet roster number or callsign",
        help="Stored as a one-way pseudonym — the raw value you type here "
             "is never saved.",
    )

    # 2026-07-11 (HANDOVER.md §5 item 3): added the CSV tab, borrowed from
    # dashboard/app.py's page_upload_session() CSV branch. Still no XLSX/DOCX/
    # audio parsing here — that stays out of the MVP's frozen scope.
    tab_text, tab_csv, tab_audio = st.tabs(
        ["📋 Paste Text", "📄 Upload CSV", "🎙️ Upload Audio"]
    )

    csv_uploader_key = f"uploaded_csv_{st.session_state['csv_key_gen']}"
    audio_uploader_key = f"uploaded_audio_{st.session_state['audio_key_gen']}"

    with tab_text:
        st.text_area(
            "Paste VHF dialogue (one utterance per line, e.g. "
            '"Maya VTS: this is Vessel Horizon...")',
            height=200,
            key="pasted_text",
            placeholder="Maya VTS: Vessel Horizon, this is Maya VTS, over.\n"
                        "Vessel Horizon: We don't copy, say again.\n"
                        "Maya VTS: QUESTION — what is your ETA?",
        )
        st.button("🗑️ Clear text", key="clear_text_btn", on_click=_clear_pasted_text)

    with tab_csv:
        st.file_uploader(
            "Upload a CSV transcript (speaker, timestamp, utterance columns)",
            type=["csv"],
            key=csv_uploader_key,
            help="Same column convention as the main dashboard's Upload "
                 "Session page — speaker and timestamp columns are optional; "
                 "utterance (or text/message/transcript) is required.",
        )
        st.button("🗑️ Clear upload / start over", key="clear_csv_btn", on_click=_clear_csv_upload)

    with tab_audio:
        uploaded = st.file_uploader("Upload a VHF recording", type=["wav", "mp3"], key=audio_uploader_key)
        if uploaded is not None:
            st.info("Audio uploaded. Functionality in progress—sample data will "
                    "be used for demonstration.")
        st.button("🗑️ Clear upload / start over", key="clear_audio_btn", on_click=_clear_audio_upload)

    if st.button("Analyze"):
        uploaded_audio = st.session_state.get(audio_uploader_key)
        uploaded_csv = st.session_state.get(csv_uploader_key)
        pasted_text = st.session_state.get("pasted_text", "")

        analysis, transcript, source = None, None, None
        st.session_state["used_audio_sample"] = False

        if uploaded_csv is not None:
            try:
                content = uploaded_csv.read().decode("utf-8", errors="replace")
                csv_rows = [r for r in csv.DictReader(io.StringIO(content))
                            if any(str(v).strip() for v in r.values())]
            except Exception as exc:
                st.error(f"Could not read CSV: {exc}")
                csv_rows = []
            if csv_rows:
                analysis = analyze_csv_rows(csv_rows)
                transcript = content
                source = "csv"
            else:
                st.warning("That CSV had no usable rows.")
        elif uploaded_audio is not None:
            transcript = SAMPLE_AUDIO_TRANSCRIPT
            st.session_state["used_audio_sample"] = True
            analysis = analyze_transcript(transcript)
            source = "audio_sample"
        elif pasted_text.strip():
            transcript = pasted_text
            analysis = analyze_transcript(transcript)
            source = "typed"
        else:
            st.warning("Paste a transcript, upload a CSV, or upload an audio file first.")

        if analysis:
            st.session_state["analysis"] = analysis

            # ── Persist the session (Increment 1: no more data loss) ──────
            store = get_store()
            user = st.session_state.get("auth_user")
            raw_operator_id = st.session_state.get("operator_id_raw", "")
            try:
                sid = store.save_session(
                    analysis,
                    transcript=transcript,
                    source=source,
                    operator_id=pseudonymize_operator_id(raw_operator_id),
                    engine_version=getattr(smcp_analysis, "__version__", ""),
                    access_token=user.access_token if user else None,
                    user_id=user.id if user else None,
                )
                st.session_state["last_saved"] = (sid, store.backend)
            except StorageError as exc:
                st.session_state["last_saved"] = None
                st.error(f"Session analysed but NOT saved: {exc}")
        elif uploaded_csv is None:
            st.session_state["analysis"] = None

    # ── Results ──────────────────────────────────────────────────────────
    analysis = st.session_state.get("analysis")
    if analysis:
        st.markdown("---")
        if st.session_state.get("used_audio_sample"):
            st.caption("Showing results for the demonstration sample transcript "
                       "(audio transcription is not implemented in this MVP).")

        saved = st.session_state.get("last_saved")
        if saved:
            sid, backend = saved
            label = ("Supabase (EU Postgres)" if backend == "supabase"
                     else "local SQLite (Supabase not configured)")
            st.caption(f"💾 Session saved to {label} — id `{sid[:8]}…`")

        render_gauge(analysis["compliance_rate"])
        st.write("")

        counts = analysis["counts"]
        max_count = max(counts.values()) if counts else 0
        for rule_id in MVP_RULE_IDS:
            render_risk_bar(rule_id, counts[rule_id], max_count)

        # Aggregate by REAL risk tier (not by a fixed rule->tier assumption).
        risk_counts = {"Critical": 0, "High": 0, "Advisory": 0}
        for rid in MVP_RULE_IDS:
            risk_counts[_RULES_BY_ID[rid]["risk"]] += counts[rid]

        total_viol = len(analysis["violations"])
        st.markdown(
            f"**Detected {total_viol} deviation{'s' if total_viol != 1 else ''}.** "
            f"{risk_counts['Critical']} critical, {risk_counts['High']} high, "
            f"{risk_counts['Advisory']} advisory."
        )

        st.write("")
        render_session_timeline(analysis["utterances"])

        st.write("")
        render_violation_table(analysis["violations"], analysis["utterances"])

        with st.expander("Show all utterances (including compliant ones)"):
            for u in analysis["utterances"]:
                if u["violations"]:
                    tags = ", ".join(v["variable_id"] for v in u["violations"])
                    st.markdown(f"- **{u['speaker']}:** {u['text']}  \n"
                                f"  ⚠️ *Flagged: {tags}*")
                else:
                    st.markdown(f"- {u['speaker']}: {u['text']}")

        st.write("")
        if st.button("View Training Recommendations →"):
            goto("recommendations")


# ═════════════════════════════════════════════════════════════════════════
# PAGE 3 — TRAINING RECOMMENDATIONS
# ═════════════════════════════════════════════════════════════════════════

def page_recommendations():
    st.markdown("## 📝 Training Recommendations")

    analysis = st.session_state.get("analysis")
    if not analysis or not analysis["violations"]:
        st.success("No violations detected in the analyzed transcript — no "
                    "recommendations to show.")
    else:
        counts = analysis["counts"]
        shown = 0
        for rule_id in MVP_RULE_IDS:
            if counts[rule_id] == 0 or shown >= 3:
                continue
            rule = _RULES_BY_ID[rule_id]
            color = RISK_COLORS[rule["risk"].upper()]
            n = counts[rule_id]
            st.markdown(
                f"""
                <div class="smcp-rec-card">
                  <h4 style="color:{color} !important;">
                    {rule['risk'].upper()} · {SHORT_NAME[rule_id]} ({n} occurrence{"s" if n != 1 else ""})
                  </h4>
                  <p><b>Deviation:</b> {rule['description']}</p>
                  <p><b>Correct SMCP template:</b> {rule['expected']} (IMO Res. A.918(22))</p>
                  <p><b>Learning module:</b> {MODULE_MAP[rule_id]}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            shown += 1

    st.write("")
    if st.button("← Back to Analysis"):
        goto("analyze")


# ═════════════════════════════════════════════════════════════════════════
# PAGE 4 — SESSION HISTORY (persisted sessions, Increment 1)
# ═════════════════════════════════════════════════════════════════════════

def page_history():
    render_user_bar()
    st.markdown("## 📚 Session History")
    store = get_store()
    st.caption(f"Storage backend: **{store.backend}** — {store.notes}")

    user = st.session_state.get("auth_user")
    if store.backend == "supabase" and user and user.role == "cadet":
        st.caption("Showing your sessions only. Instructors see the full roster.")
    token = user.access_token if user else None

    try:
        sessions = store.list_sessions(limit=50, access_token=token)
    except StorageError as exc:
        st.error(f"Could not load sessions: {exc}")
        sessions = []

    if not sessions:
        st.info("No saved sessions yet. Analyse a transcript and it will "
                "appear here — even after the app restarts.")
    else:
        st.markdown(f"**{len(sessions)} saved session"
                    f"{'s' if len(sessions) != 1 else ''}** (newest first)")
        for s in sessions:
            created = str(s.get("created_at", ""))[:19].replace("T", " ")
            counts = s.get("violation_counts") or {}
            total_viol = sum(counts.values()) if counts else 0
            with st.expander(
                f"{created} · {s.get('source','?')} · "
                f"{s.get('total_utterances', 0)} utterances · "
                f"compliance {s.get('compliance_rate', 0):.0f}% · "
                f"{total_viol} violation{'s' if total_viol != 1 else ''}"
            ):
                if counts:
                    for rid in MVP_RULE_IDS:
                        if counts.get(rid):
                            st.markdown(f"- **{SHORT_NAME[rid]}** ({rid}): "
                                        f"{counts[rid]}")
                if st.button("Show transcript & detail", key=f"det_{s['id']}"):
                    full = store.get_session(s["id"], access_token=token)
                    if full:
                        st.code(full.get("transcript") or "(no transcript stored)")
                        for v in (full.get("violations") or []):
                            st.markdown(
                                f"- ⚠️ **{v.get('variable_id')}** "
                                f"({v.get('risk')}): {v.get('text_excerpt','')}")

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("← Home"):
            goto("home")
    with c2:
        if st.button("Analyze a new session →"):
            goto("analyze")


# ═════════════════════════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════════════════════════

def main():
    init_state()
    inject_theme()

    store = get_store()

    # Auth is only enforced when Supabase is actually configured — the
    # local SQLite fallback stays fully open so the MVP is still testable
    # offline without a Supabase project (per the original design).
    if store.backend == "supabase":
        if not st.session_state["auth_user"]:
            render_login()
            return
        if not st.session_state["gdpr_consent"]:
            render_gdpr_banner()
            return
    else:
        st.caption("⚠️ Supabase not configured — running without authentication "
                   "(local SQLite mode).")

    page = st.session_state["page"]
    if page == "home":
        page_home()
    elif page == "analyze":
        page_analyze()
    elif page == "recommendations":
        page_recommendations()
    elif page == "history":
        page_history()
    else:
        page_home()


if __name__ == "__main__":
    main()
