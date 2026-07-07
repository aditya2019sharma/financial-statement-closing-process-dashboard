# ═══════════════════════════════════════════════════════════════════════════════
# generate_tb.py — builds trial_balance.csv by rolling up journal_entries.csv,
# then deliberately seeds a handful of tie-out breaks and one out-of-balance
# period so the testing suite has real issues to catch.
# ═══════════════════════════════════════════════════════════════════════════════
import pandas as pd
import numpy as np
import json
from generate_coa import build_coa

rng = np.random.default_rng(11)

COA = build_coa()
JE = pd.read_csv("journal_entries.csv")

with open("seeded_anomalies.json") as f:
    seeded = json.load(f)

# ── Roll up JE activity by period + account ───────────────────────────────────
activity = (JE.groupby(["period", "account_id"])
            .agg(debit_activity=("debit", "sum"), credit_activity=("credit", "sum"))
            .reset_index())

periods = sorted(JE["period"].unique())
account_ids = COA["account_id"].tolist()
normal_balance = COA.set_index("account_id")["normal_balance"].to_dict()

rows = []
running_balance = {aid: 0.0 for aid in account_ids}

for period in periods:
    period_activity = activity[activity.period == period].set_index("account_id")
    for aid in account_ids:
        deb = float(period_activity.loc[aid, "debit_activity"]) if aid in period_activity.index else 0.0
        cred = float(period_activity.loc[aid, "credit_activity"]) if aid in period_activity.index else 0.0
        beg_bal = running_balance[aid]

        if normal_balance[aid] == "Debit":
            net_change = deb - cred
        else:
            net_change = cred - deb

        end_bal = beg_bal + net_change
        rows.append({
            "period": period, "account_id": aid,
            "beginning_balance": round(beg_bal, 2),
            "debit_activity": round(deb, 2),
            "credit_activity": round(cred, 2),
            "ending_balance": round(end_bal, 2),
        })
        running_balance[aid] = end_bal

tb = pd.DataFrame(rows)

# ═══════════════════════════════════════════════════════════════════════════════
# SEED: 5 account/period combos where TB ending balance is manually overridden
# and no longer ties to the JE roll-forward (simulates a manual TB adjustment
# made outside the sub-ledger, or a data extract sync issue)
# ═══════════════════════════════════════════════════════════════════════════════
tie_out_breaks = []
candidates = tb.sample(n=5, random_state=3)
for idx in candidates.index:
    bump = float(rng.choice([-1, 1])) * float(rng.uniform(500, 4000))
    tb.loc[idx, "ending_balance"] = round(tb.loc[idx, "ending_balance"] + bump, 2)
    tie_out_breaks.append({
        "period": tb.loc[idx, "period"],
        "account_id": int(tb.loc[idx, "account_id"]),
        "break_amount": round(bump, 2),
    })
seeded["tb_tie_out_breaks"] = tie_out_breaks

# ═══════════════════════════════════════════════════════════════════════════════
# SEED: one period where total debits != total credits at the TB level
# (out-of-balance trial balance — simulates a posting error or one-sided entry)
# ═══════════════════════════════════════════════════════════════════════════════
oob_period = "2024-09"
oob_idx = tb[(tb.period == oob_period) & (tb.account_id == 20500)].index
if len(oob_idx):
    tb.loc[oob_idx[0], "credit_activity"] += 3_250.00
seeded["tb_out_of_balance_period"] = oob_period

tb.to_csv("trial_balance.csv", index=False)
with open("seeded_anomalies.json", "w") as f:
    json.dump(seeded, f, indent=2, default=str)

print(f"✅ trial_balance.csv created — {len(tb):,} rows ({len(periods)} periods × {len(account_ids)} accounts)")
print(f"✅ seeded_anomalies.json updated with TB-level anomalies")
