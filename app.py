import streamlit as st
import pandas as pd
from agent import load_data, run_agent_for_contractor, run_agent_for_all

st.set_page_config(page_title="Contractor Compliance Agent", layout="wide")

st.title("🛠️ Contractor Compliance Agent")
st.caption("Oil, Gas & Mining — Agentic compliance verification before site access")

contractors, training, permits, insurance, toolbox = load_data()

tab1, tab2 = st.tabs(["📋 Single Contractor Check", "📊 Site-Wide Dashboard"])

# ---------------- TAB 1 ----------------
with tab1:
    st.subheader("Run Compliance Check")

    selected_id = st.selectbox(
        "Select Contractor",
        contractors["contractor_id"] + " - " + contractors["name"]
    ).split(" - ")[0]

    contractor_info = contractors[contractors["contractor_id"] == selected_id].iloc[0]

    col1, col2, col3 = st.columns(3)
    col1.metric("Name", contractor_info["name"])
    col2.metric("Role", contractor_info["role"])
    col3.metric("Site", contractor_info["site"])

    if st.button("Run Agentic Compliance Check", type="primary"):
        steps, overall = run_agent_for_contractor(selected_id, training, permits, insurance, toolbox)

        st.markdown("### ✅ Access Readiness Checklist")

        for category, (status, issues) in steps.items():
            icon = "✅" if status == "PASS" else "❌"
            with st.expander(f"{icon} {category} — {status}", expanded=(status == "FAIL")):
                if issues:
                    for issue in issues:
                        st.write(f"- {issue}")
                else:
                    st.write("All checks passed.")

        st.markdown("---")
        if overall == "ACCESS GRANTED":
            st.success(f"### 🟢 {overall}")
        else:
            st.error(f"### 🔴 {overall}")

# ---------------- TAB 2 ----------------
with tab2:
    st.subheader("Site-Wide Compliance Overview")

    if st.button("Run Compliance Check for All Contractors"):
        results_df = run_agent_for_all(contractors, training, permits, insurance, toolbox)
        st.session_state["results_df"] = results_df

    if "results_df" in st.session_state:
        results_df = st.session_state["results_df"]

        col1, col2, col3 = st.columns(3)
        total = len(results_df)
        granted = (results_df["overall_status"] == "ACCESS GRANTED").sum()
        denied = total - granted

        col1.metric("Total Contractors", total)
        col2.metric("Access Granted", granted)
        col3.metric("Access Denied", denied)

        site_filter = st.multiselect("Filter by Site", options=results_df["site"].unique(), default=results_df["site"].unique())
        status_filter = st.multiselect("Filter by Overall Status", options=["ACCESS GRANTED", "ACCESS DENIED"], default=["ACCESS GRANTED", "ACCESS DENIED"])

        filtered = results_df[
            results_df["site"].isin(site_filter) & results_df["overall_status"].isin(status_filter)
        ]

        def color_status(val):
            if val == "PASS" or val == "ACCESS GRANTED":
                return "background-color: #d4edda"
            elif val == "FAIL" or val == "ACCESS DENIED":
                return "background-color: #f8d7da"
            return ""

        st.dataframe(
            filtered.style.applymap(color_status, subset=[
                "training_status", "permit_status", "insurance_status", "toolbox_status", "overall_status"
            ]),
            use_container_width=True
        )

        csv = filtered.to_csv(index=False).encode("utf-8")
        st.download_button("Download Report as CSV", csv, "compliance_report.csv", "text/csv")