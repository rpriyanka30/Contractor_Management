import os
import subprocess
import sys

import pandas as pd
import streamlit as st

import agent
import rules

st.set_page_config(page_title="Contractor Compliance Agent", layout="wide", page_icon="🛡️")

DATA_DIR = rules.DATA_DIR
APP_DIR = os.path.dirname(os.path.abspath(__file__))

# ============================================================== THEME / CSS ====
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    * {
        font-family: 'Inter', sans-serif;
    }

    /* ===== APP BACKGROUND ===== */
    .stApp {
        background:
            radial-gradient(circle at top right, rgba(245,166,35,0.12), transparent 25%),
            radial-gradient(circle at bottom left, rgba(61,214,140,0.08), transparent 25%),
            linear-gradient(135deg, #0b1020 0%, #111827 40%, #0f172a 100%);
        color: #F8FAFC;
    }

    /* ===== MAIN CONTAINER ===== */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1450px;
    }

    /* ===== SIDEBAR ===== */
    section[data-testid="stSidebar"] {
        background: rgba(15, 23, 42, 0.82);
        backdrop-filter: blur(18px);
        border-right: 1px solid rgba(255,255,255,0.08);
    }

    /* ===== SIDE LABELS (section headings inside the sidebar) ===== */
    .side-label {
        color: #94A3B8;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin: 0.4rem 0 0.5rem 0;
    }

    /* ===== AGENT STATUS INDICATORS ===== */
    .agent-status-ok,
    .agent-status-bad {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        font-size: 0.85rem;
        font-weight: 600;
        padding: 0.35rem 0.7rem;
        border-radius: 999px;
        border: 1px solid transparent;
    }
    .agent-status-ok {
        color: #86EFAC;
        background: rgba(61,214,140,0.14);
        border-color: rgba(61,214,140,0.32);
    }
    .agent-status-bad {
        color: #FCA5A5;
        background: rgba(248,113,113,0.14);
        border-color: rgba(248,113,113,0.32);
    }

    /* ===== TOOL-CALL TRACE (in the Ask the Agent tab) ===== */
    .tool-summary {
        padding: 0.4rem 0.1rem 0.1rem 0.1rem;
        font-size: 0.9rem;
    }
    .tname {
        font-family: 'Inter', sans-serif;
        font-weight: 700;
        color: #F5A623;
        background: rgba(245,166,35,0.12);
        padding: 0.15rem 0.5rem;
        border-radius: 6px;
        margin-right: 0.3rem;
    }

    /* ===== HEADER ===== */
    .hero{
        position:relative;
        padding:40px;
        border-radius:24px;
        background:linear-gradient(
            135deg,
            rgba(245,166,35,.12),
            rgba(17,24,39,.95)
        );
        overflow:hidden;
        border:1px solid rgba(255,255,255,.08);
        box-shadow: 0 15px 40px rgba(0,0,0,.35);
        margin-bottom:30px;
    }

    .hero::after{
        content:"";
        position:absolute;
        right:-70px;
        top:-70px;
        width:250px;
        height:250px;
        background:#F5A623;
        opacity:.18;
        filter:blur(90px);
        border-radius:50%;
    }

    .hero h1 {
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.03em;
    }

    .hero p {
        color: #CBD5E1;
        margin-top: 0.45rem;
        font-size: 1rem;
    }

    /* ===== KPI CARDS ===== */
    .kpi-row{
        display:grid;
        grid-template-columns: repeat(5, minmax(170px, 1fr));
        gap:18px;
        margin:25px 0;
    }

    .kpi-card {
        background: rgba(17, 24, 39, 0.72);
        backdrop-filter: blur(18px);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 20px;
        padding: 1.2rem 1.3rem;
        position: relative;
        overflow: hidden;
        transition: all 0.25s ease;
        box-shadow: 0 10px 24px rgba(0,0,0,0.22);
    }

    .kpi-card::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: var(--bar, linear-gradient(90deg, #F5A623, #FFD166));
    }

    .kpi-card:hover {
        transform: translateY(-3px);
        border-color: rgba(245,166,35,0.35);
        box-shadow: 0 16px 36px rgba(0,0,0,0.32);
    }

    .kpi-label {
        color: #94A3B8;
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.55rem;
    }

    .kpi-value {
        font-size: 2.2rem;
        font-weight: 800;
        line-height: 1;
        color: #F8FAFC;
    }

    .kpi-value.ok { color: #3DD68C; }
    .kpi-value.bad { color: #F87171; }
    .kpi-value.warn { color: #FBBF24; }

    /* ===== STATUS PILLS ===== */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.45rem 0.9rem;
        border-radius: 999px;
        font-weight: 700;
        font-size: 0.82rem;
        border: 1px solid transparent;
    }

    .pill-cleared {
        background: rgba(61,214,140,0.14);
        color: #86EFAC;
        border-color: rgba(61,214,140,0.32);
    }

    .pill-not-cleared {
        background: rgba(248,113,113,0.14);
        color: #FCA5A5;
        border-color: rgba(248,113,113,0.32);
    }

    .pill-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: currentColor;
    }

    /* ===== DETAIL CARD ===== */
    .detail-card {
        background: rgba(17, 24, 39, 0.72);
        backdrop-filter: blur(18px);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 22px;
        padding: 1.6rem;
        box-shadow: 0 10px 28px rgba(0,0,0,0.24);
        margin-bottom: 1rem;
    }

    .detail-name {
        font-size: 1.5rem;
        font-weight: 800;
        margin: 0;
    }

    .detail-meta {
        color: #94A3B8;
        margin-top: 0.35rem;
        font-size: 0.95rem;
    }

    /* ===== CHAT MESSAGES ===== */
    div[data-testid="stChatMessage"] {
        background: rgba(17,24,39,0.62);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 18px;
        padding: 0.4rem 0.2rem;
        backdrop-filter: blur(10px);
    }

    /* ===== DATAFRAME ===== */
    div[data-testid="stDataFrame"] {
        border-radius: 18px;
        overflow: hidden;
        border: 1px solid rgba(255,255,255,0.08);
        box-shadow: 0 8px 22px rgba(0,0,0,0.18);
    }

    /* ===== BUTTONS ===== */
    .stButton > button {
        border-radius: 14px;
        border: 1px solid rgba(255,255,255,0.10);
        background: linear-gradient(135deg, #F5A623, #D97706);
        color: white;
        font-weight: 700;
        padding: 0.65rem 1rem;
        transition: all 0.2s ease;
        box-shadow: 0 8px 18px rgba(245,166,35,0.22);
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 12px 24px rgba(245,166,35,0.30);
    }

    /* ===== TABS ===== */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        margin-bottom: 0.5rem;
    }

    .stTabs [data-baseweb="tab"] {
        background: rgba(17,24,39,0.62);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 14px;
        padding: 0.6rem 1rem;
        color: #CBD5E1;
        font-weight: 700;
    }

    .stTabs [aria-selected="true"] {
        background: rgba(245,166,35,0.16);
        border-color: rgba(245,166,35,0.34);
        color: #F8FAFC;
    }

    /* ===== METRICS ===== */
    div[data-testid="metric-container"] {
        background: rgba(17,24,39,0.62);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 18px;
        padding: 1rem;
        backdrop-filter: blur(12px);
    }

    /* ===== TOP HEADER BAR (default Streamlit chrome) ===== */
    [data-testid="stHeader"] {
        background: rgba(11,16,32,0.0);
    }
    [data-testid="stToolbar"] { right: 1rem; }

    /* ===== SCROLLBAR ===== */
    ::-webkit-scrollbar { width: 10px; height: 10px; }
    ::-webkit-scrollbar-thumb {
        background: rgba(148,163,184,0.35);
        border-radius: 999px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(148,163,184,0.55);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def pill(status: str) -> str:
    cls = "pill-cleared" if status == "CLEARED" else "pill-not-cleared"
    label = "CLEARED" if status == "CLEARED" else "NOT CLEARED"
    return f'<span class="pill {cls}"><span class="pill-dot"></span>{label}</span>'


# ============================================================== HEADER =========
st.markdown("""
<div class="hero">

<div style="display:flex;justify-content:space-between;align-items:center;">

<div>

<h1>🛡️ Contractor Compliance & Site-Access Agent</h1>

<p>
Real-time contractor verification across training, permits, insurance,
and toolbox records.
<br>
Deterministic Compliance Engine + Local Agentic AI Orchestration
</p>

</div>

<div style="text-align:right;">

<div class="kpi-label">DOMAIN</div>
<div style="font-size:20px;font-weight:700;">
Oil, Gas & Mining
</div>

<div style="margin-top:8px;color:#94A3B8;">
Contractor Management
</div>

<div style="color:#F5A623;">
Enterprise Demo v1.0
</div>

</div>

</div>

</div>
""", unsafe_allow_html=True)

if not os.path.exists(os.path.join(DATA_DIR, "contractors.csv")):
    st.info("No data found yet. Generate synthetic contractor records to get started.")
    if st.button("⚡ Generate synthetic contractor data", type="primary"):
        os.makedirs(DATA_DIR, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(APP_DIR, "generate_data.py")], check=True)
        st.rerun()
    st.stop()

contractors_df = pd.read_csv(os.path.join(DATA_DIR, "contractors.csv"))

with st.sidebar:
    st.markdown('<div class="side-label">Filters</div>', unsafe_allow_html=True)
    sites = ["All"] + sorted(contractors_df.site.unique().tolist())
    site_filter = st.selectbox("Site", sites, label_visibility="collapsed")
    status_filter = st.selectbox("Status", ["All", "CLEARED", "NOT CLEARED"], label_visibility="collapsed")

    st.divider()
    st.markdown('<div class="side-label">🤖 Agent status</div>', unsafe_allow_html=True)
    if agent.is_ollama_available():
        st.markdown(
            f'<div class="agent-status-ok">● Connected — model: {agent.MODEL}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="agent-status-bad">● Ollama not detected</div>',
            unsafe_allow_html=True,
        )
        with st.expander("How to fix"):
            st.markdown(
                "1. Install from **ollama.com**\n"
                "2. Run `ollama serve`\n"
                "3. Pull a model: `ollama pull llama3.1`"
            )

    st.divider()
    if st.button("🔄 Regenerate synthetic data", use_container_width=True):
        subprocess.run([sys.executable, os.path.join(APP_DIR, "generate_data.py")], check=True)
        st.cache_data.clear()
        st.rerun()


@st.cache_data(ttl=60)
def get_all_results():
    return rules.evaluate_all()


results = get_all_results()
df = pd.DataFrame(
    [
        {
            "Contractor ID": r["contractor_id"],
            "Name": r["name"],
            "Company": r["company"],
            "Role": r["role"],
            "Site": r["site"],
            "Status": r["status"],
            "Score": r["compliance_score"],
            "Days to next expiry": r["days_to_next_expiry"],
            "Expiry risk": "⚠️" if r["expiry_risk"] else "",
        }
        for r in results
    ]
)

filtered = df.copy()
if site_filter != "All":
    filtered = filtered[filtered.Site == site_filter]
if status_filter != "All":
    filtered = filtered[filtered.Status == status_filter]

tab1, tab2, tab3 = st.tabs(["📋 Access Readiness Checklist", "🔍 Contractor Detail", "💬 Ask the Agent"])

# ---------------------------------------------------------------- tab 1 ----
with tab1:
    summary = rules.site_summary(None if site_filter == "All" else site_filter)

    site_results = results if site_filter == "All" else [r for r in results if r["site"] == site_filter]
    avg_score = round(sum(r["compliance_score"] for r in site_results) / len(site_results)) if site_results else 0

    st.markdown(
        f"""
        <div class="kpi-row">
            <div class="kpi-card" style="--bar:#98A2B3;">
                <div class="kpi-label">Total Contractors</div>
                <div class="kpi-value">{summary['total_contractors']}</div>
            </div>
            <div class="kpi-card" style="--bar:#3DD68C;">
                <div class="kpi-label">Cleared</div>
                <div class="kpi-value ok">{summary['cleared']}</div>
            </div>
            <div class="kpi-card" style="--bar:#F0554A;">
                <div class="kpi-label">Not Cleared</div>
                <div class="kpi-value bad">{summary['not_cleared']}</div>
            </div>
            <div class="kpi-card" style="--bar:#F5A623;">
                <div class="kpi-label">Expiry Risk (≤14d)</div>
                <div class="kpi-value warn">{summary['at_expiry_risk']}</div>
            </div>
            <div class="kpi-card" style="--bar:#F5A623;">
                <div class="kpi-label">Avg Compliance</div>
                <div class="kpi-value">{avg_score}%</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    st.subheader("Compliance Dashboard")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.caption("Contractors by Status")
        st.bar_chart(filtered["Status"].value_counts(), color="#F5A623")
    with col2:
        st.caption("Contractors by Site")
        st.bar_chart(filtered["Site"].value_counts(), color="#F5A623")

    with col3:
        st.metric(
            "Average Compliance",
            f"{avg_score}%",
            delta="Excellent" if avg_score > 85 else "Needs Work",
        )

    st.caption("Compliance Scores")
    st.bar_chart(filtered.set_index("Contractor ID")["Score"], color="#F5A623")

    st.write("")
    st.caption("Full checklist — sortable, filterable")

    def highlight(row):
        if row.Status == "CLEARED":
            return ["background-color: #d7f5df; color: #14532d; font-weight: 600"] * len(row)
        return ["background-color: #fbdada; color: #7f1d1d; font-weight: 600"] * len(row)

    st.dataframe(
        filtered.style.apply(highlight, axis=1),
        use_container_width=True,
        hide_index=True,
    )

    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download checklist as CSV", csv_bytes, "access_readiness_checklist.csv", "text/csv")

# ---------------------------------------------------------------- tab 2 ----
with tab2:
    if filtered.empty:
        st.info("No contractors match the current filters.")
    else:
        search = st.text_input("🔍 Search Contractor", placeholder="Enter contractor ID or name...")

        if search:
            matches = filtered[
                filtered["Name"].str.contains(search, case=False, regex=False)
                | filtered["Contractor ID"].str.contains(search, case=False, regex=False)
            ]
        else:
            matches = filtered

        if matches.empty:
            st.warning("No contractor found.")
        else:
            cid = st.selectbox("Select contractor", matches["Contractor ID"].tolist())
            detail = rules.evaluate_contractor(cid)

            st.markdown(
                f"""
                <div class="detail-card">

                <h2 style="margin-bottom:5px;">
                👤 {detail['name']}
                </h2>

                <div class="detail-meta">

                🏢 {detail['company']}

                <br>

                🧰 {detail['role']}

                <br>

                📍 {detail['site']}

                </div>

                <br>

                {pill(detail['status'])}

                <br><br>

                <div style="font-size:34px;
                font-weight:800;
                color:#F5A623;">

                {detail['compliance_score']}%

                </div>

                <div style="color:#94A3B8;">

                Compliance Score

                </div>

                </div>
                """,
                unsafe_allow_html=True,
            )

            st.progress(detail["compliance_score"] / 100)

            if detail["compliance_score"] > 80:
                st.success("Excellent compliance")
            elif detail["compliance_score"] > 50:
                st.warning("Needs attention")
            else:
                st.error("High compliance risk")

            if detail["expiry_risk"]:
                st.warning(
                    f"⚠️ Currently cleared, but a credential expires in "
                    f"{detail['days_to_next_expiry']} day(s) — schedule renewal now."
                )

            st.write("")
            for cat, result in detail["checks"].items():
                icon = "✅" if result["pass"] else "❌"
                with st.expander(f"{icon}  {cat.capitalize()}", expanded=not result["pass"]):
                    for d in result["details"]:
                        st.markdown(f"- {d}")

# ---------------------------------------------------------------- tab 3 ----
with tab3:
    st.caption(
        "Ask natural-language questions. The agent calls the same rule engine used above "
        "as tools — it never invents a compliance status."
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "display_history" not in st.session_state:
        st.session_state.display_history = []
    if "sample_prompt" not in st.session_state:
        st.session_state.sample_prompt = None

    for m in st.session_state.display_history:
        with st.chat_message(m["role"]):
            st.write(m["content"])

    if not st.session_state.display_history:
        st.markdown('<div class="side-label">💡 Try asking</div>', unsafe_allow_html=True)
        ecol1, ecol2 = st.columns(2)
        with ecol1:
            if st.button("Is C007 cleared?", use_container_width=True):
                st.session_state.sample_prompt = "Is C007 cleared for site access?"
            if st.button("Who is not cleared?", use_container_width=True):
                st.session_state.sample_prompt = "Who is not cleared?"
        with ecol2:
            if st.button("Site A Summary", use_container_width=True):
                st.session_state.sample_prompt = "Give me Site A summary."
            if st.button("Expiring Soon", use_container_width=True):
                st.session_state.sample_prompt = "Which contractors have something expiring in the next 10 days?"

    typed_prompt = st.chat_input("e.g. 'Is C007 cleared for site access?' or 'Who's expiring soon at Site B?'")
    prompt = typed_prompt or st.session_state.sample_prompt
    st.session_state.sample_prompt = None

    if prompt:
        st.session_state.display_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            if not agent.is_ollama_available():
                reply = (
                    "Ollama isn't running, so I can't reason about your question yet — "
                    "but the Checklist and Detail tabs work without it, since those use "
                    "the rule engine directly. Start Ollama and pull a model to enable this chat."
                )
                st.write(reply)
            else:
                with st.spinner("Thinking (calling compliance tools)..."):
                    reply, st.session_state.chat_history, trace = agent.run_agent(
                        prompt, st.session_state.chat_history
                    )
                st.write(reply)

                if trace:
                    with st.expander(f"🔧 {len(trace)} tool call(s) made by the agent"):
                        for tool in trace:
                            result = tool["result"]
                            args_str = ", ".join(f"{k}={v}" for k, v in tool["args"].items()) or "—"
                            st.markdown(
                                f"""
                                <div class="tool-summary">
                                    <span class="tname">{tool['tool']}</span>
                                    <span style="color:#98A2B3;">({args_str})</span>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                            if isinstance(result, dict) and "status" in result:
                                badge_col, score_col = st.columns([1, 2])
                                with badge_col:
                                    st.markdown(pill(result["status"]), unsafe_allow_html=True)
                                if "compliance_score" in result:
                                    with score_col:
                                        st.caption(f"Score: {result['compliance_score']}%")
                            with st.expander("Raw tool output", expanded=False):
                                st.json(result)
                            st.write("")

            st.session_state.display_history.append({"role": "assistant", "content": reply})