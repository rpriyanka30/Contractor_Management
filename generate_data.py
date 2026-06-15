import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()
random.seed(42)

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
        completed = random.random() > 0.2  # 80% chance completed
        if completed:
            completed_date = fake.date_between(start_date="-2y", end_date="today")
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
        issue_date = fake.date_between(start_date="-60d", end_date="today")
        valid_days = random.choice([7, 14, 30])
        expiry_date = issue_date + timedelta(days=valid_days)
        permits.append({
            "contractor_id": c["contractor_id"],
            "permit_type": random.choice(permit_types),
            "permit_number": fake.bothify(text="PMT-####-???"),
            "issue_date": issue_date,
            "expiry_date": expiry_date,
            "status": random.choice(["Active", "Active", "Active", "Expired", "Revoked"])
        })
df_permits = pd.DataFrame(permits)

# Insurance
insurance = []
for c in contractors:
    has_insurance = random.random() > 0.15
    if has_insurance:
        issue_date = fake.date_between(start_date="-1y", end_date="today")
        expiry_date = issue_date + timedelta(days=365)
        coverage = random.choice([500000, 1000000, 2000000, 5000000])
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
df_contractors.to_csv("data/contractors.csv", index=False)
df_training.to_csv("data/training_logs.csv", index=False)
df_permits.to_csv("data/permits.csv", index=False)
df_insurance.to_csv("data/insurance.csv", index=False)
df_toolbox.to_csv("data/toolbox_talks.csv", index=False)

print("Synthetic data generated successfully in /data folder")