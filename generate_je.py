# ═══════════════════════════════════════════════════════════════════════════════
# generate_je.py — builds journal_entries.csv (line-item level) with realistic
# transaction patterns AND deliberately seeded anomalies for the testing suite
# to catch. An "answer key" of seeded issues is saved to seeded_anomalies.json
# so results can be validated / referenced in the README.
# ═══════════════════════════════════════════════════════════════════════════════
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from generate_coa import build_coa

rng = np.random.default_rng(7)

COA = build_coa().set_index("account_id")
PERIODS = [f"2024-{m:02d}" for m in range(1, 13)]
EMPLOYEES = ["J.Alvarez", "M.Chen", "R.Patel", "S.Osei", "T.Nguyen", "K.Brooks",
             "D.Ferreira", "L.Kowalski", "A.Haddad", "P.Silva", "E.Martins", "N.Volkov"]
CONTROLLERS = ["Controller.Rossi", "Controller.Kim"]  # prepare/approve adjusting entries
APPROVAL_THRESHOLD = 10_000

je_rows = []
je_counter = 1
seeded = {"out_of_balance_jes": [], "sod_violations": [], "round_dollar": [],
          "weekend_afterhours": [], "threshold_avoidance": [], "duplicates": [],
          "backdated": [], "reclassified_accounts": []}


def next_je_id():
    global je_counter
    jid = f"JE-2024-{je_counter:06d}"
    je_counter += 1
    return jid


def rand_business_datetime(period, weekend_ok=False, after_hours_ok=False):
    year, month = map(int, period.split("-"))
    day = int(rng.integers(1, 28))
    dt = datetime(year, month, day)
    if not weekend_ok:
        while dt.weekday() >= 5:
            dt += timedelta(days=1)
    hour = int(rng.integers(7, 19)) if not after_hours_ok else int(rng.integers(0, 24))
    minute = int(rng.integers(0, 60))
    return dt.replace(hour=hour, minute=minute)


def add_je(period, lines, entry_type, prepared_by, approved_by, description,
           weekend=False, after_hours=False, backdate_to_next_period=False):
    """lines: list of (account_id, debit, credit)"""
    jid = next_je_id()
    posting_dt = rand_business_datetime(period, weekend_ok=weekend, after_hours_ok=after_hours)

    if backdate_to_next_period:
        year, month = map(int, period.split("-"))
        nm = month + 1 if month < 12 else 1
        ny = year if month < 12 else year + 1
        created_dt = datetime(ny, nm, int(rng.integers(10, 20)), int(rng.integers(9, 18)))
        seeded["backdated"].append(jid)
    else:
        created_dt = posting_dt + timedelta(hours=float(rng.uniform(0, 4)))

    for account_id, debit, credit in lines:
        je_rows.append({
            "je_id": jid,
            "line_id": f"{jid}-L{len(je_rows)+1}",
            "period": period,
            "posting_date": posting_dt.strftime("%Y-%m-%d"),
            "account_id": account_id,
            "account_type_at_posting": COA.loc[account_id, "account_type"],
            "debit": round(debit, 2),
            "credit": round(credit, 2),
            "description": description,
            "entry_type": entry_type,
            "prepared_by": prepared_by,
            "approved_by": approved_by,
            "source_system": "Manual" if entry_type in ("Adjusting", "Manual", "Reclass") else "System",
            "created_timestamp": created_dt.strftime("%Y-%m-%d %H:%M:%S"),
        })

    if prepared_by == approved_by and entry_type != "Standard":
        seeded["sod_violations"].append(jid)
    return jid


# ═══════════════════════════════════════════════════════════════════════════════
# 1. STANDARD RECURRING TRANSACTIONS (System-generated, majority of volume)
# ═══════════════════════════════════════════════════════════════════════════════
for period in PERIODS:
    n_sales = int(rng.integers(18, 28))
    for _ in range(n_sales):
        amt = round(float(rng.gamma(3, 9000)), 2)
        rev_acct = int(rng.choice([40000, 40500]))
        add_je(period, [(10500, amt, 0), (rev_acct, 0, amt)],
               "Standard", "SYSTEM", "SYSTEM", "Customer sales invoice")

    n_cogs = int(rng.integers(12, 20))
    for _ in range(n_cogs):
        amt = round(float(rng.gamma(3, 5000)), 2)
        add_je(period, [(50000, amt, 0), (11000, 0, amt)],
               "Standard", "SYSTEM", "SYSTEM", "COGS recognition on shipment")

    # Payroll — twice a month
    for _ in range(2):
        gross = round(float(rng.uniform(180_000, 240_000)), 2)
        benefits = round(gross * 0.18, 2)
        add_je(period, [(51000, gross, 0), (51500, benefits, 0), (10000, 0, gross + benefits)],
               "Standard", "SYSTEM", "SYSTEM", "Payroll run")

    n_ap = int(rng.integers(10, 18))
    for _ in range(n_ap):
        amt = round(float(rng.gamma(2, 4000)), 2)
        add_je(period, [(20000, amt, 0), (10000, 0, amt)],
               "Standard", "SYSTEM", "SYSTEM", "Vendor payment")

    n_purch = int(rng.integers(8, 14))
    for _ in range(n_purch):
        amt = round(float(rng.gamma(2, 6000)), 2)
        add_je(period, [(11000, amt, 0), (20000, 0, amt)],
               "Standard", "SYSTEM", "SYSTEM", "Inventory purchase on account")

    n_opex = int(rng.integers(10, 16))
    for _ in range(n_opex):
        acct = int(rng.choice([52000, 52500, 53500, 54000, 54500]))
        amt = round(float(rng.gamma(2, 2500)), 2)
        payer = int(rng.choice([10000, 20000]))
        add_je(period, [(acct, amt, 0), (payer, 0, amt)],
               "Standard", "SYSTEM", "SYSTEM", "Operating expense")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. ADJUSTING ENTRIES (month-end, prepared by controllers)
# ═══════════════════════════════════════════════════════════════════════════════
for period in PERIODS:
    prep = str(rng.choice(CONTROLLERS))
    appr = str(rng.choice(CONTROLLERS))

    dep = round(float(rng.uniform(38_000, 52_000)), 2)
    add_je(period, [(53000, dep, 0), (12100, 0, dep)],
           "Adjusting", prep, appr, "Monthly depreciation")

    bad_debt = round(float(rng.uniform(4_000, 9_000)), 2)
    add_je(period, [(56000, bad_debt, 0), (10600, 0, bad_debt)],
           "Adjusting", prep, appr, "Bad debt allowance true-up")

    accrual = round(float(rng.uniform(15_000, 40_000)), 2)
    acct = int(rng.choice([51000, 52000, 54000]))
    add_je(period, [(acct, accrual, 0), (20500, 0, accrual)],
           "Adjusting", prep, appr, "Accrued expense true-up")

    def_rev = round(float(rng.uniform(10_000, 25_000)), 2)
    add_je(period, [(22000, def_rev, 0), (40500, 0, def_rev)],
           "Adjusting", prep, appr, "Deferred revenue recognition")

    tax = round(float(rng.uniform(20_000, 60_000)), 2)
    add_je(period, [(55500, tax, 0), (21500, 0, tax)],
           "Adjusting", prep, appr, "Income tax provision")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. RECLASS ENTRIES — a few move between DIFFERENT account_type buckets, i.e.
#    the CoA classification for these accounts was changed mid-year (simulates
#    a mapping drift that the "classification consistency" test should catch)
# ═══════════════════════════════════════════════════════════════════════════════
reclass_accounts = [12500, 20500, 54000]  # will get a "wrong" type in H2 2024
seeded["reclassified_accounts"] = reclass_accounts
for period in PERIODS[6:]:  # Jul–Dec: simulate a stale/incorrect type tag at posting time
    for acct in reclass_accounts:
        idx = len(je_rows)
    # inject a couple of reclass JEs per H2 month using a MISLABELED account_type_at_posting
    for _ in range(2):
        acct = int(rng.choice(reclass_accounts))
        amt = round(float(rng.uniform(2_000, 8_000)), 2)
        other = int(rng.choice([54500, 20000, 12000]))
        jid = add_je(period, [(acct, amt, 0), (other, 0, amt)],
                     "Reclass", str(rng.choice(EMPLOYEES)), str(rng.choice(CONTROLLERS)),
                     "Account reclassification adjustment")
        # overwrite account_type_at_posting for this account's line to a WRONG value
        wrong_type = {"Asset": "Expense", "Liability": "Asset", "Expense": "Liability"}
        for row in je_rows:
            if row["je_id"] == jid and row["account_id"] == acct:
                true_type = COA.loc[acct, "account_type"]
                row["account_type_at_posting"] = wrong_type.get(true_type, "Asset")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. MANUAL ENTRIES with embedded red flags
# ═══════════════════════════════════════════════════════════════════════════════

# 4a. Segregation-of-duties violations (same preparer & approver) — 25 entries
for _ in range(25):
    period = str(rng.choice(PERIODS))
    person = str(rng.choice(EMPLOYEES))
    amt = round(float(rng.uniform(1_500, 8_000)), 2)
    acct = int(rng.choice([54000, 54500, 52500]))
    add_je(period, [(acct, amt, 0), (20000, 0, amt)],
           "Manual", person, person, "Manual vendor invoice correction")

# 4b. Round-dollar entries — 40 entries
for _ in range(40):
    period = str(rng.choice(PERIODS))
    amt = float(rng.choice([1000, 2000, 5000, 10000, 15000, 20000, 25000]))
    acct = int(rng.choice([54000, 51000, 52000, 20500]))
    jid = add_je(period, [(acct, amt, 0), (20000, 0, amt)],
                 "Manual", str(rng.choice(EMPLOYEES)), str(rng.choice(CONTROLLERS)),
                 "Manual round-sum adjustment")
    seeded["round_dollar"].append(jid)

# 4c. Weekend / after-hours postings — 30 entries
for _ in range(30):
    period = str(rng.choice(PERIODS))
    amt = round(float(rng.uniform(2_000, 12_000)), 2)
    acct = int(rng.choice([54000, 51000, 52500]))
    jid = add_je(period, [(acct, amt, 0), (20000, 0, amt)],
                 "Manual", str(rng.choice(EMPLOYEES)), str(rng.choice(CONTROLLERS)),
                 "Off-hours manual entry", weekend=True, after_hours=True)
    seeded["weekend_afterhours"].append(jid)

# 4d. Threshold-avoidance entries — just under the $10,000 approval limit, self-approved
for _ in range(20):
    period = str(rng.choice(PERIODS))
    amt = round(float(rng.uniform(9_400, 9_990)), 2)
    person = str(rng.choice(EMPLOYEES))
    acct = int(rng.choice([54000, 54500]))
    jid = add_je(period, [(acct, amt, 0), (20000, 0, amt)],
                 "Manual", person, person, "Consulting fee payment")
    seeded["threshold_avoidance"].append(jid)

# 4e. Duplicate entries — same account/amount/date posted twice — 15 pairs
for _ in range(15):
    period = str(rng.choice(PERIODS))
    amt = round(float(rng.uniform(3_000, 15_000)), 2)
    acct = int(rng.choice([54000, 52000, 51000]))
    dt = rand_business_datetime(period)
    for _dup in range(2):
        jid = next_je_id()
        je_rows.append({
            "je_id": jid, "line_id": f"{jid}-L{len(je_rows)+1}", "period": period,
            "posting_date": dt.strftime("%Y-%m-%d"), "account_id": acct,
            "account_type_at_posting": COA.loc[acct, "account_type"],
            "debit": amt, "credit": 0, "description": "Vendor invoice payment",
            "entry_type": "Manual", "prepared_by": str(rng.choice(EMPLOYEES)),
            "approved_by": str(rng.choice(CONTROLLERS)), "source_system": "Manual",
            "created_timestamp": dt.strftime("%Y-%m-%d %H:%M:%S"),
        })
        jid2 = next_je_id()
        je_rows.append({
            "je_id": jid2, "line_id": f"{jid2}-L{len(je_rows)+1}", "period": period,
            "posting_date": dt.strftime("%Y-%m-%d"), "account_id": 20000,
            "account_type_at_posting": COA.loc[20000, "account_type"],
            "debit": 0, "credit": amt, "description": "Vendor invoice payment",
            "entry_type": "Manual", "prepared_by": str(rng.choice(EMPLOYEES)),
            "approved_by": str(rng.choice(CONTROLLERS)), "source_system": "Manual",
            "created_timestamp": dt.strftime("%Y-%m-%d %H:%M:%S"),
        })
    seeded["duplicates"].append({"account_id": acct, "amount": amt, "date": dt.strftime("%Y-%m-%d")})

# 4f. Backdated entries — created well into the following period — 10 entries
for _ in range(10):
    period = str(rng.choice(PERIODS[:11]))  # not December, needs a "next period"
    amt = round(float(rng.uniform(4_000, 18_000)), 2)
    acct = int(rng.choice([51000, 52000, 54000]))
    add_je(period, [(acct, amt, 0), (20500, 0, amt)],
           "Manual", str(rng.choice(EMPLOYEES)), str(rng.choice(CONTROLLERS)),
           "Late-recorded expense entry", backdate_to_next_period=True)

# ═══════════════════════════════════════════════════════════════════════════════
# 5. OUT-OF-BALANCE ENTRIES — 8 JEs where debit ≠ credit (data extract issue)
# ═══════════════════════════════════════════════════════════════════════════════
for _ in range(8):
    period = str(rng.choice(PERIODS))
    amt = round(float(rng.uniform(2_000, 9_000)), 2)
    shortfall = round(float(rng.uniform(50, 500)), 2)  # missing/truncated line
    acct = int(rng.choice([54000, 52000, 51000]))
    jid = add_je(period, [(acct, amt, 0), (20000, 0, amt - shortfall)],
                 "Manual", str(rng.choice(EMPLOYEES)), str(rng.choice(CONTROLLERS)),
                 "Manual entry — possible incomplete line item")
    seeded["out_of_balance_jes"].append(jid)

# ═══════════════════════════════════════════════════════════════════════════════
# ASSEMBLE & SAVE
# ═══════════════════════════════════════════════════════════════════════════════
je_df = pd.DataFrame(je_rows)
je_df.to_csv("journal_entries.csv", index=False)

with open("seeded_anomalies.json", "w") as f:
    json.dump(seeded, f, indent=2, default=str)

print(f"✅ journal_entries.csv created — {len(je_df):,} lines across {je_df['je_id'].nunique():,} JEs")
print(f"✅ seeded_anomalies.json created (answer key for validation)")
