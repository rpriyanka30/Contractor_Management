"""
Synthetic data generator for the Contractor Compliance Agent.
Creates contractors.csv, training_logs.csv, permits.csv, insurance.csv,
and toolbox_talks.csv under ./data/.

Run this once before starting the app:
    python generate_data.py
"""

import os
import random
from datetime import timedelta

import pandas as pd
from faker import Faker

fake = Faker()
random.seed(42)
Faker.seed(42)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

N_CONTRACTORS = 30

contractors = []
for i in range(1, N_CONTRACTORS + 1):
    contractors.append({
        "contractor_id": f"C{i:03d}",
        "name": fake.name(),
        "company": fake.company(),
        "role": random.choice(["Welder", "Rigger", "Electrician", "Operator", "Scaffolder", "Technician"]),
        "site": random.choice(["Site A - Refinery", "Site B - Offshore Platform", "Site C - Pipeline Yard"]),
    })
df_contractors = pd.DataFrame(contractors)

# Training logs
trainings = []
required_trainings = ["H2S Safety", "Fire Watch", "Confined Space", "Working at Heights", "First Aid"]
for c in contractors:
    for t in required_trainings:
        completed = random.random() > 0.05  # 95% chance completed
        if completed:
            completed_date = fake.date_between(start_date="-385d", end_date="today")
            expiry_date = completed_date + timedelta(days=365)
        else:
            completed_date = None
            expiry_date = None
        trainings.append({
            "contractor_id": c["contractor_id"],
            "training_name": t,
            "completed": completed,
            "completion_date": completed_date,
            "expiry_date": expiry_date
        })
df_training = pd.DataFrame(trainings)

# Permits
permit_types = ["Hot Work Permit", "Confined Space Permit", "Electrical Work Permit", "Excavation Permit"]
permits = []
for c in contractors:
    n_permits = random.randint(1, 2)
    for _ in range(n_permits):
        issue_date = fake.date_between(start_date="-15d", end_date="today")
        valid_days = random.choice([14, 30, 45, 60])
        expiry_date = issue_date + timedelta(days=valid_days)
        permits.append({
            "contractor_id": c["contractor_id"],
            "permit_type": random.choice(permit_types),
            "permit_number": fake.bothify(text="PMT-####-???"),
            "issue_date": issue_date,
            "expiry_date": expiry_date,
            "status": random.choices(
                ["Active", "Expired", "Revoked"], weights=[5, 1, 1]
            )[0]
        })
df_permits = pd.DataFrame(permits)

# Insurance
insurance = []
for c in contractors:
    has_insurance = random.random() > 0.08
    if has_insurance:
        issue_date = fake.date_between(start_date="-1y", end_date="today")
        expiry_date = issue_date + timedelta(days=365)
        coverage = random.choices(
            [500000, 1000000, 2000000, 5000000], weights=[1, 3, 3, 3]
        )[0]
    else:
        issue_date = None
        expiry_date = None
        coverage = 0
    insurance.append({
        "contractor_id": c["contractor_id"],
        "policy_number": fake.bothify(text="INS-#####-??") if has_insurance else None,
        "coverage_amount": coverage,
        "issue_date": issue_date,
        "expiry_date": expiry_date,
        "min_required_coverage": 1000000
    })
df_insurance = pd.DataFrame(insurance)

# Toolbox talks
toolbox = []
for c in contractors:
    last_talk_date = fake.date_between(start_date="-30d", end_date="today")
    attended = random.random() > 0.1
    toolbox.append({
        "contractor_id": c["contractor_id"],
        "last_toolbox_talk_date": last_talk_date if attended else None,
        "topic": random.choice([
            "Slip/Trip/Fall Hazards", "PPE Compliance", "Lockout-Tagout",
            "Emergency Evacuation", "Hot Work Precautions"
        ]),
        "attended": attended
    })
df_toolbox = pd.DataFrame(toolbox)

# Save all
df_contractors.to_csv(os.path.join(DATA_DIR, "contractors.csv"), index=False)
df_training.to_csv(os.path.join(DATA_DIR, "training_logs.csv"), index=False)
df_permits.to_csv(os.path.join(DATA_DIR, "permits.csv"), index=False)
df_insurance.to_csv(os.path.join(DATA_DIR, "insurance.csv"), index=False)
df_toolbox.to_csv(os.path.join(DATA_DIR, "toolbox_talks.csv"), index=False)

print(f"Synthetic data generated successfully in {DATA_DIR}")
