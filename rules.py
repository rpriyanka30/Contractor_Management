"""
Deterministic Compliance Rule Engine
-------------------------------------
This module is the "ground truth" for contractor site-access decisions.
Every pass/fail is computed directly from dates and status fields in the
data - never guessed or inferred by an LLM. The agentic layer (agent.py)
calls into this module as a set of *tools* so the LLM can reason about,
summarize, and explain results in natural language, but it can never
override a compliance decision. This separation (deterministic engine +
LLM reasoning layer) is the core design choice of this project.
"""

import os
from datetime import date, datetime

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

REQUIRED_TRAININGS = ["H2S Safety", "Fire Watch", "Confined Space", "Working at Heights", "First Aid"]
TOOLBOX_RECENCY_DAYS = 30
EXPIRY_WARNING_DAYS = 14


def _load():
    contractors = pd.read_csv(os.path.join(DATA_DIR, "contractors.csv"))
    training = pd.read_csv(os.path.join(DATA_DIR, "training_logs.csv"),
                            parse_dates=["completion_date", "expiry_date"])
    permits = pd.read_csv(os.path.join(DATA_DIR, "permits.csv"),
                           parse_dates=["issue_date", "expiry_date"])
    insurance = pd.read_csv(os.path.join(DATA_DIR, "insurance.csv"),
                             parse_dates=["issue_date", "expiry_date"])
    toolbox = pd.read_csv(os.path.join(DATA_DIR, "toolbox_talks.csv"),
                           parse_dates=["last_toolbox_talk_date"])
    return contractors, training, permits, insurance, toolbox


def _to_date(x):
    if x is None or (isinstance(x, float) and pd.isna(x)) or pd.isna(x):
        return None
    if isinstance(x, (pd.Timestamp, datetime)):
        return x.date()
    return x


def evaluate_training(contractor_id, training_df, today):
    rows = training_df[training_df.contractor_id == contractor_id]
    issues = []
    ok = True
    seen = set()
    for _, r in rows.iterrows():
        seen.add(r.training_name)
        exp = _to_date(r.expiry_date)
        if not bool(r.completed) or exp is None:
            ok = False
            issues.append(f"{r.training_name}: not completed")
        elif exp < today:
            ok = False
            issues.append(f"{r.training_name}: expired on {exp}")
    missing = set(REQUIRED_TRAININGS) - seen
    for m in missing:
        ok = False
        issues.append(f"{m}: no record")
    if ok and not issues:
        issues = ["All required trainings current"]
    return ok, issues


def evaluate_permits(contractor_id, permits_df, today):
    rows = permits_df[permits_df.contractor_id == contractor_id]
    valid = rows[(rows.status == "Active") & (rows.expiry_date.dt.date >= today)]
    if len(valid) > 0:
        return True, [
            f"Valid: {r.permit_type} ({r.permit_number}) exp {r.expiry_date.date()}"
            for _, r in valid.iterrows()
        ]
    issues = []
    for _, r in rows.iterrows():
        issues.append(f"{r.permit_type} ({r.permit_number}): {r.status}, exp {_to_date(r.expiry_date)}")
    if not issues:
        issues = ["No permit records found"]
    return False, issues


def evaluate_insurance(contractor_id, insurance_df, today):
    row = insurance_df[insurance_df.contractor_id == contractor_id]
    if row.empty or pd.isna(row.iloc[0].policy_number):
        return False, ["No active insurance policy on file"]
    r = row.iloc[0]
    exp = _to_date(r.expiry_date)
    issues = []
    ok = True
    if exp is None or exp < today:
        ok = False
        issues.append(f"Policy expired on {exp}")
    if r.coverage_amount < r.min_required_coverage:
        ok = False
        issues.append(f"Coverage ${r.coverage_amount:,.0f} below required ${r.min_required_coverage:,.0f}")
    if ok:
        issues.append(f"Policy {r.policy_number} valid to {exp}, coverage ${r.coverage_amount:,.0f}")
    return ok, issues


def evaluate_toolbox(contractor_id, toolbox_df, today):
    row = toolbox_df[toolbox_df.contractor_id == contractor_id]
    if row.empty:
        return False, ["No toolbox talk record"]
    r = row.iloc[0]
    last = _to_date(r.last_toolbox_talk_date)
    if not bool(r.attended) or last is None:
        return False, ["Did not attend most recent toolbox talk"]
    days_since = (today - last).days
    if days_since > TOOLBOX_RECENCY_DAYS:
        return False, [f"Last toolbox talk {days_since} days ago (limit {TOOLBOX_RECENCY_DAYS}d) on '{r.topic}'"]
    return True, [f"Attended '{r.topic}' {days_since} day(s) ago"]


def compliance_score(checks):
    """Weighted 0-100 score across the four categories (not just pass/fail)."""
    weights = {"training": 35, "permits": 30, "insurance": 25, "toolbox": 10}
    return sum(weights[k] for k, v in checks.items() if v["pass"])


def days_to_next_expiry(contractor_id, training_df, permits_df, insurance_df, today):
    """
    Proactive 'expiry radar': the nearest upcoming expiry across all valid
    credentials, even for a contractor who is currently fully cleared.
    Lets a compliance officer act before someone loses site access.
    """
    candidates = []
    t = training_df[(training_df.contractor_id == contractor_id) & (training_df.completed == True)]
    for _, r in t.iterrows():
        exp = _to_date(r.expiry_date)
        if exp and exp >= today:
            candidates.append((exp - today).days)
    p = permits_df[(permits_df.contractor_id == contractor_id) & (permits_df.status == "Active")]
    for _, r in p.iterrows():
        exp = _to_date(r.expiry_date)
        if exp and exp >= today:
            candidates.append((exp - today).days)
    ins = insurance_df[insurance_df.contractor_id == contractor_id]
    if not ins.empty:
        exp = _to_date(ins.iloc[0].expiry_date)
        if exp and exp >= today:
            candidates.append((exp - today).days)
    return min(candidates) if candidates else None


def evaluate_contractor(contractor_id, today=None):
    if today is None:
        today = date.today()
    contractors, training, permits, insurance, toolbox = _load()
    crow = contractors[contractors.contractor_id == contractor_id]
    if crow.empty:
        return None
    info = crow.iloc[0].to_dict()

    checks = {}
    for key, fn, df in [
        ("training", evaluate_training, training),
        ("permits", evaluate_permits, permits),
        ("insurance", evaluate_insurance, insurance),
        ("toolbox", evaluate_toolbox, toolbox),
    ]:
        ok, issues = fn(contractor_id, df, today)
        checks[key] = {"pass": ok, "details": issues}

    overall_cleared = all(c["pass"] for c in checks.values())
    score = compliance_score(checks)
    next_expiry = days_to_next_expiry(contractor_id, training, permits, insurance, today)
    risk_flag = overall_cleared and next_expiry is not None and next_expiry <= EXPIRY_WARNING_DAYS

    return {
        "contractor_id": contractor_id,
        "name": info["name"],
        "company": info["company"],
        "role": info["role"],
        "site": info["site"],
        "status": "CLEARED" if overall_cleared else "NOT CLEARED",
        "compliance_score": score,
        "checks": checks,
        "days_to_next_expiry": next_expiry,
        "expiry_risk": risk_flag,
        "evaluated_on": str(today),
    }


def evaluate_all(today=None):
    contractors, *_ = _load()
    return [evaluate_contractor(cid, today) for cid in contractors.contractor_id]


def list_by_status(status, today=None):
    status = status.upper()
    return [r for r in evaluate_all(today) if r["status"] == status]


def list_expiring_soon(days=EXPIRY_WARNING_DAYS, today=None):
    return [
        r for r in evaluate_all(today)
        if r["days_to_next_expiry"] is not None and r["days_to_next_expiry"] <= days
    ]


def site_summary(site=None, today=None):
    results = evaluate_all(today)
    if site:
        results = [r for r in results if r["site"] == site]
    total = len(results)
    cleared = sum(1 for r in results if r["status"] == "CLEARED")
    return {
        "site": site or "All Sites",
        "total_contractors": total,
        "cleared": cleared,
        "not_cleared": total - cleared,
        "clearance_rate_pct": round(100 * cleared / total, 1) if total else 0,
        "at_expiry_risk": sum(1 for r in results if r["expiry_risk"]),
    }


def find_contractor_by_name(name_fragment):
    contractors, *_ = _load()
    matches = contractors[contractors.name.str.contains(name_fragment, case=False, na=False)]
    return matches.contractor_id.tolist()
