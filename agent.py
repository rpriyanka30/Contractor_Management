import pandas as pd
from datetime import date

REQUIRED_TRAININGS = ["H2S Safety", "Fire Watch", "Confined Space", "Working at Heights", "First Aid"]

def load_data():
    contractors = pd.read_csv("data/contractors.csv")
    training = pd.read_csv("data/training_logs.csv", parse_dates=["completion_date", "expiry_date"])
    permits = pd.read_csv("data/permits.csv", parse_dates=["issue_date", "expiry_date"])
    insurance = pd.read_csv("data/insurance.csv", parse_dates=["issue_date", "expiry_date"])
    toolbox = pd.read_csv("data/toolbox_talks.csv", parse_dates=["last_toolbox_talk_date"])
    return contractors, training, permits, insurance, toolbox


def check_training(contractor_id, training_df):
    today = pd.Timestamp(date.today())
    records = training_df[training_df["contractor_id"] == contractor_id]
    issues = []
    for t in REQUIRED_TRAININGS:
        row = records[records["training_name"] == t]
        if row.empty or not bool(row.iloc[0]["completed"]):
            issues.append(f"Missing training: {t}")
            continue
        expiry = row.iloc[0]["expiry_date"]
        if pd.notna(expiry) and expiry < today:
            issues.append(f"Expired training: {t} (expired {expiry.date()})")
    status = "PASS" if not issues else "FAIL"
    return status, issues


def check_permits(contractor_id, permits_df):
    today = pd.Timestamp(date.today())
    records = permits_df[permits_df["contractor_id"] == contractor_id]
    issues = []
    if records.empty:
        return "FAIL", ["No permits on file"]
    active_valid = records[
        (records["status"] == "Active") & (records["expiry_date"] >= today)
    ]
    if active_valid.empty:
        for _, r in records.iterrows():
            if r["status"] != "Active":
                issues.append(f"{r['permit_type']} status: {r['status']}")
            elif r["expiry_date"] < today:
                issues.append(f"{r['permit_type']} expired on {r['expiry_date'].date()}")
        status = "FAIL"
    else:
        status = "PASS"
    return status, issues


def check_insurance(contractor_id, insurance_df):
    record = insurance_df[insurance_df["contractor_id"] == contractor_id]
    if record.empty:
        return "FAIL", ["No insurance record found"]
    r = record.iloc[0]
    issues = []
    today = pd.Timestamp(date.today())

    if pd.isna(r["policy_number"]):
        issues.append("No active insurance policy")
        return "FAIL", issues

    if r["coverage_amount"] < r["min_required_coverage"]:
        issues.append(
            f"Coverage ${r['coverage_amount']:,.0f} below required ${r['min_required_coverage']:,.0f}"
        )

    if pd.notna(r["expiry_date"]) and r["expiry_date"] < today:
        issues.append(f"Insurance expired on {r['expiry_date'].date()}")

    status = "PASS" if not issues else "FAIL"
    return status, issues


def check_toolbox(contractor_id, toolbox_df):
    today = pd.Timestamp(date.today())
    record = toolbox_df[toolbox_df["contractor_id"] == contractor_id]
    if record.empty:
        return "FAIL", ["No toolbox talk record found"]
    r = record.iloc[0]
    issues = []
    if not bool(r["attended"]) or pd.isna(r["last_toolbox_talk_date"]):
        issues.append("Has not attended a toolbox talk")
        return "FAIL", issues

    days_since = (today - r["last_toolbox_talk_date"]).days
    if days_since > 30:
        issues.append(f"Last toolbox talk was {days_since} days ago (>30 day limit)")

    status = "PASS" if not issues else "FAIL"
    return status, issues


def run_agent_for_contractor(contractor_id, training_df, permits_df, insurance_df, toolbox_df):
    """
    Simulates an agentic pipeline: runs each verification step sequentially,
    aggregates results, and produces a final access decision.
    """
    steps = {}
    steps["Training"] = check_training(contractor_id, training_df)
    steps["Permits"] = check_permits(contractor_id, permits_df)
    steps["Insurance"] = check_insurance(contractor_id, insurance_df)
    steps["Toolbox Talk"] = check_toolbox(contractor_id, toolbox_df)

    overall = "ACCESS GRANTED" if all(v[0] == "PASS" for v in steps.values()) else "ACCESS DENIED"
    return steps, overall


def run_agent_for_all(contractors_df, training_df, permits_df, insurance_df, toolbox_df):
    results = []
    for _, c in contractors_df.iterrows():
        steps, overall = run_agent_for_contractor(
            c["contractor_id"], training_df, permits_df, insurance_df, toolbox_df
        )
        results.append({
            "contractor_id": c["contractor_id"],
            "name": c["name"],
            "company": c["company"],
            "role": c["role"],
            "site": c["site"],
            "training_status": steps["Training"][0],
            "permit_status": steps["Permits"][0],
            "insurance_status": steps["Insurance"][0],
            "toolbox_status": steps["Toolbox Talk"][0],
            "overall_status": overall
        })
    return pd.DataFrame(results)