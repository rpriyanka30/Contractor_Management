import os
import subprocess
import sys

import pandas as pd
import streamlit as st

import agent
import rules

st.set_page_config(page_title="Contractor Compliance Agent", layout="wide", page_icon="🛡️")

DATA_DIR = rules.DATA_DIR

st.title("🛡️ Contractor Compliance & Site-Access Agent")
st.caption(
    "Oil, Gas & Mining · Contractor Management · Agentic AI "
    "(deterministic rule engine + local, free, open-source LLM via Ollama)"
)

if not os.path.exists(os.path.join(DATA_DIR, "contractors.csv")):
    st.warning("No data found yet. Generate synthetic contractor records to get started.")
    if st.button("Generate synthetic contractor data"):
        os.makedirs(DATA_DIR, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "generate_data.py")], check=True)
        st.rerun()
    st.stop()

contractors_df = pd.read_csv(os.path.join(DATA_DIR, "contractors.csv"))

with st.sidebar:
    st.header("Filters")
    sites = ["All"] + sorted(contractors_df.site.unique().tolist())
    site_filter = st.selectbox("Site", sites)
    status_filter = st.selectbox("Status", ["All", "CLEARED", "NOT CLEARED"])

    st.divider()
    st.subheader("🤖 Agent status")
    if agent.is_ollama_available():
        st.success(f"Ollama connected — model: {agent.MODEL}")
    else:
        st.error(
            "Ollama not detected.\n\n"
            "1. Install from https://ollama.com\n"
            "2. Run `ollama serve`\n"
            "3. Pull a model: `ollama pull llama3.1`"
        )

    st.divider()
    if st.button("🔄 Regenerate synthetic data"):
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "generate_data.py")], check=True)
        st.cache_data.clear()
        st.rerun()


@st.cache_data(ttl=60)
def get_all_results():
    return rules.evaluate_all()


results = get_all_results()
df = pd.DataFrame([{
    "Contractor ID": r["contractor_id"],
    "Name": r["name"],
    "Company": r["company"],
    "Role": r["role"],
    "Site": r["site"],
    "Status": r["status"],
    "Score": r["compliance_score"],
    "Days to next expiry": r["days_to_next_expiry"],
    "Expiry risk": "⚠️" if r["expiry_risk"] else "",
} for r in results])

filtered = df.copy()
if site_filter != "All":
    filtered = filtered[filtered.Site == site_filter]
if status_filter != "All":
    filtered = filtered[filtered.Status == status_filter]

tab1, tab2, tab3 = st.tabs(["📋 Access Readiness Checklist", "🔍 Contractor Detail", "💬 Ask the Agent"])

with tab1:
    summary = rules.site_summary(None if site_filter == "All" else site_filter)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total contractors", summary["total_contractors"])
    c2.metric("Cleared", summary["cleared"])
    c3.metric("Not cleared", summary["not_cleared"])
    c4.metric("Expiry risk (≤14d)", summary["at_expiry_risk"])

    def highlight(row):
        color = "#d4f7d4" if row.Status == "CLEARED" else "#f7d4d4"
        return [f"background-color: {color}"] * len(row)

    st.dataframe(filtered.style.apply(highlight, axis=1), use_container_width=True, hide_index=True)

    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download checklist as CSV", csv_bytes, "access_readiness_checklist.csv", "text/csv")

with tab2:
    if filtered.empty:
        st.info("No contractors match the current filters.")
    else:
        cid = st.selectbox("Select contractor", filtered["Contractor ID"].tolist())
        detail = rules.evaluate_contractor(cid)

        st.subheader(f"{detail['name']} ({detail['contractor_id']}) — {detail['role']} @ {detail['site']}")
        badge = "🟢 CLEARED" if detail["status"] == "CLEARED" else "🔴 NOT CLEARED"
        st.markdown(f"### {badge}  ·  Score: {detail['compliance_score']}/100")

        if detail["expiry_risk"]:
            st.warning(
                f"⚠️ Currently cleared, but a credential expires in "
                f"{detail['days_to_next_expiry']} day(s) — schedule renewal now."
            )

        for cat, result in detail["checks"].items():
            icon = "✅" if result["pass"] else "❌"
            with st.expander(f"{icon} {cat.capitalize()}", expanded=not result["pass"]):
                for d in result["details"]:
                    st.write("- " + d)

with tab3:
    st.caption(
        "Ask natural-language questions. The agent calls the same rule engine used above "
        "as tools — it never invents a compliance status."
    )
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "display_history" not in st.session_state:
        st.session_state.display_history = []

    for m in st.session_state.display_history:
        with st.chat_message(m["role"]):
            st.write(m["content"])

    prompt = st.chat_input("e.g. 'Is C007 cleared for site access?' or 'Who's expiring soon at Site B?'")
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
                    with st.expander("🔧 Tool calls made by the agent"):
                        st.json(trace)
            st.session_state.display_history.append({"role": "assistant", "content": reply})
