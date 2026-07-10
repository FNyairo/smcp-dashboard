"""
SMCP Compliance Dashboard — MVP
================================
A minimal, 4-page Streamlit demo of the SMCP compliance detector.

This version calls the REAL evaluated detection engine — now extracted
into the standalone package smcp_analysis/ at the project root
(Two-Increment Plan, Increment 1) — the same code that produced
dashboard/eval_results_real_after_fix.csv against the 2,238-turn annotated
corpus. It then filters the engine's output down to the 3 variables frozen
for this MVP (see SMCP_Dashboard_MVP_Scope.md):

    V1.1  Identification    F1 0.995  risk = Critical
    V2.1  QUESTION marker   F1 0.791  risk = High
    V4.3  Contractions      F1 0.972  risk = Advisory

NEW in Increment 1: every analysed session is PERSISTED — to Supabase
Postgres (EU) when SUPABASE_URL / SUPABASE_KEY are configured in
.streamlit/secrets.toml or the environment, otherwise to a local SQLite
file (smcp_sessions.db at the project root) so the MVP is testable
offline today. A Session History page lists everything saved.

Everything else (the other 8 implemented rules, the other 34 corpus
variables, semantic matching, real audio transcription, auth, hosting)
is intentionally NOT surfaced here.

HOW TO RUN
----------
    pip install streamlit requests
    streamlit run mvp/app.py

This file must live in the `mvp/` folder alongside the rest of the SMCP
Dashboard project, since it imports the smcp_analysis/ package from the
project root.
"""

import sys
from pathlib import Path

import streamlit as st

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
# CONFIG — MVP scope frozen to these 3 variable IDs only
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
F1_PCT = {"V1.1": 99.5, "V2.1": 79.1, "V4.3": 97.2}

SHORT_NAME = {"V1.1": "Identification", "V2.1": "QUESTION Marker", "V4.3": "Contractions"}

MODULE_MAP = {
    "V1.1": "Module 1: Vessel Identification & Initial Contact",
    "V2.1": "Module 2: Message Markers",
    "V4.3": "Module 4: Standard Phraseology & Avoiding Ambiguity",
}

RISK_COLORS = {"CRITICAL": "#e63946", "HIGH": "#f4a300", "ADVISORY": "#ffd60a"}
RISK_RANK = {"Critical": 0, "High": 1, "Advisory": 2}

# Ordered Critical -> High -> Advisory using the REAL risk tier from RULES,
# not an assumed one.
MVP_RULE_IDS = sorted(
    ["V1.1", "V2.1", "V4.3"],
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


# ═════════════════════════════════════════════════════════════════════════
# ANALYSIS — real engine (smcp_analysis.analyse_utterances), MVP-filtered
# ═════════════════════════════════════════════════════════════════════════

def analyze_transcript(raw_text: str) -> dict:
    """Run the REAL detection engine, then filter its output to the 3
    variables frozen for this MVP (V1.1, V2.1, V4.3).

    One utterance per non-empty line. Lines may optionally be formatted as
    "Speaker: utterance text" — if no colon is present the whole line is
    treated as the utterance with an "Unknown" speaker.

    The engine itself runs all 11 of its implemented rules against every
    utterance (exactly as it did for the corpus evaluation); this function
    simply hides everything outside the MVP's 3-variable scope from the
    session's results.
    """
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    rows = []
    for line in lines:
        if ":" in line:
            speaker, _, content = line.partition(":")
            speaker, content = speaker.strip(), content.strip()
        else:
            speaker, content = "Unknown", line
        if content:
            rows.append({"speaker": speaker, "utterance": content})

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
    compliance_rate = round((clean / total) * 100, 1) if total else 0.0

    counts = {rid: 0 for rid in MVP_RULE_IDS}
    for v in all_violations:
        counts[v["variable_id"]] += 1

    return {
        "utterances": mvp_utterances,
        "violations": all_violations,
        "counts": counts,
        "total_utterances": total,
        "compliance_rate": compliance_rate,
    }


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

def page_analyze():
    st.markdown("## 📤 Load & Analyze")

    st.text_input(
        "Operator ID (optional)",
        key="operator_id_raw",
        placeholder="e.g. cadet roster number or callsign",
        help="Stored as a one-way pseudonym — the raw value you type here "
             "is never saved.",
    )

    tab_text, tab_audio = st.tabs(["📋 Paste Text", "🎙️ Upload Audio"])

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

    with tab_audio:
        uploaded = st.file_uploader("Upload a VHF recording", type=["wav", "mp3"], key="uploaded_audio")
        if uploaded is not None:
            st.info("Audio uploaded. Functionality in progress—sample data will "
                    "be used for demonstration.")

    if st.button("Analyze"):
        uploaded_audio = st.session_state.get("uploaded_audio")
        pasted_text = st.session_state.get("pasted_text", "")

        transcript = None
        if uploaded_audio is not None:
            transcript = SAMPLE_AUDIO_TRANSCRIPT
            st.session_state["used_audio_sample"] = True
        elif pasted_text.strip():
            transcript = pasted_text
            st.session_state["used_audio_sample"] = False
        else:
            st.warning("Paste a transcript or upload an audio file first.")

        if transcript:
            analysis = analyze_transcript(transcript)
            st.session_state["analysis"] = analysis

            # ── Persist the session (Increment 1: no more data loss) ──────
            if analysis:
                source = ("audio_sample" if st.session_state["used_audio_sample"]
                          else "typed")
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

        with st.expander("Show utterance-level detail"):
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
