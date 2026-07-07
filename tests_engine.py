# ═══════════════════════════════════════════════════════════════════════════════
# tests_engine.py — the analytical core: runs all financial reporting /
# audit-analytics tests against journal_entries.csv, trial_balance.csv, and
# chart_of_accounts.csv. Import run_all_tests() from app.py, or run standalone
# for a printed summary.
# ═══════════════════════════════════════════════════════════════════════════════
import pandas as pd
import numpy as np

APPROVAL_THRESHOLD = 10_000
THRESHOLD_BAND = 600          # "just under" = within this $ amount of the threshold
ROUND_DOLLAR_MULTIPLE = 1000
TIE_OUT_TOLERANCE = 0.01       # $ tolerance for rounding


def load_data(coa_path="chart_of_accounts.csv", je_path="journal_entries.csv",
              tb_path="trial_balance.csv"):
    coa = pd.read_csv(coa_path)
    je = pd.read_csv(je_path, parse_dates=["posting_date", "created_timestamp"])
    tb = pd.read_csv(tb_path)
    return coa, je, tb


# ── Test 1: JE balance test ───────────────────────────────────────────────────
def test_je_balance(je):
    g = je.groupby("je_id").agg(total_debit=("debit", "sum"), total_credit=("credit", "sum"))
    g["diff"] = (g["total_debit"] - g["total_credit"]).round(2)
    flagged = g[g["diff"].abs() > TIE_OUT_TOLERANCE].reset_index()
    return flagged, {"tested": len(g), "flagged": len(flagged)}


# ── Test 2: JE → TB tie-out ───────────────────────────────────────────────────
def test_je_to_tb_tieout(je, tb, coa):
    normal_bal = coa.set_index("account_id")["normal_balance"].to_dict()
    je_roll = (je.groupby(["period", "account_id"])
               .agg(je_debit=("debit", "sum"), je_credit=("credit", "sum"))
               .reset_index())
    merged = tb.merge(je_roll, on=["period", "account_id"], how="left").fillna(0)
    merged["expected_activity"] = merged.apply(
        lambda r: r["je_debit"] - r["je_credit"] if normal_bal.get(r["account_id"]) == "Debit"
        else r["je_credit"] - r["je_debit"], axis=1)
    merged["reported_activity"] = merged.apply(
        lambda r: r["debit_activity"] - r["credit_activity"] if normal_bal.get(r["account_id"]) == "Debit"
        else r["credit_activity"] - r["debit_activity"], axis=1)
    merged["tie_out_diff"] = (merged["reported_activity"] - merged["expected_activity"]).round(2)
    flagged = merged[merged["tie_out_diff"].abs() > TIE_OUT_TOLERANCE]
    flagged = flagged[["period", "account_id", "expected_activity", "reported_activity", "tie_out_diff"]]
    return flagged.reset_index(drop=True), {"tested": len(merged), "flagged": len(flagged)}


# ── Test 3: TB balance test (debits = credits per period) ────────────────────
def test_tb_balance(tb):
    g = tb.groupby("period").agg(total_debit=("debit_activity", "sum"),
                                  total_credit=("credit_activity", "sum")).reset_index()
    g["diff"] = (g["total_debit"] - g["total_credit"]).round(2)
    flagged = g[g["diff"].abs() > TIE_OUT_TOLERANCE].reset_index(drop=True)
    return flagged, {"tested": len(g), "flagged": len(flagged)}


# ── Test 4: Account classification consistency ───────────────────────────────
def test_classification_consistency(je, coa):
    current_type = coa.set_index("account_id")["account_type"].to_dict()
    je = je.copy()
    je["current_account_type"] = je["account_id"].map(current_type)
    mismatch = je[je["account_type_at_posting"] != je["current_account_type"]]
    summary = (mismatch.groupby(["account_id", "account_type_at_posting", "current_account_type"])
               .agg(je_count=("je_id", "nunique"), total_amount=("debit", "sum"))
               .reset_index())
    return summary, {"tested": je["account_id"].nunique(), "flagged": summary["account_id"].nunique() if len(summary) else 0}


# ── Test 5: Adjusting / manual entry analysis ─────────────────────────────────
def test_adjusting_manual_summary(je):
    je_hdr = je.groupby(["je_id", "entry_type", "period"]).agg(amount=("debit", "sum")).reset_index()
    summary = je_hdr.groupby("entry_type").agg(
        je_count=("je_id", "nunique"), total_amount=("amount", "sum"),
        avg_amount=("amount", "mean")).reset_index()
    period_end_clustering = (je_hdr[je_hdr.entry_type.isin(["Adjusting", "Manual", "Reclass"])]
                              .groupby("period").agg(count=("je_id", "nunique")).reset_index())
    return summary, period_end_clustering


# ── Test 6: Segregation of duties (same preparer & approver) ─────────────────
def test_segregation_of_duties(je):
    hdr = je.drop_duplicates("je_id")
    flagged = hdr[(hdr["prepared_by"] == hdr["approved_by"]) & (hdr["prepared_by"] != "SYSTEM")]
    return flagged[["je_id", "period", "prepared_by", "approved_by", "entry_type", "description"]].reset_index(drop=True), \
        {"tested": hdr["prepared_by"].ne("SYSTEM").sum(), "flagged": len(flagged)}


# ── Test 7: Round-dollar entries ──────────────────────────────────────────────
def test_round_dollar(je):
    hdr = je.groupby("je_id").agg(amount=("debit", "sum"), period=("period", "first"),
                                   entry_type=("entry_type", "first")).reset_index()
    hdr = hdr[hdr["amount"] > 0]
    flagged = hdr[(hdr["amount"] % ROUND_DOLLAR_MULTIPLE == 0)]
    return flagged.reset_index(drop=True), {"tested": len(hdr), "flagged": len(flagged)}


# ── Test 8: Weekend / after-hours postings ────────────────────────────────────
def test_weekend_afterhours(je):
    hdr = je.drop_duplicates("je_id").copy()
    hdr["is_weekend"] = hdr["posting_date"].dt.weekday >= 5
    hdr["is_after_hours"] = ~hdr["created_timestamp"].dt.hour.between(7, 19)
    flagged = hdr[hdr["is_weekend"] | hdr["is_after_hours"]]
    return flagged[["je_id", "period", "posting_date", "created_timestamp", "prepared_by",
                     "is_weekend", "is_after_hours"]].reset_index(drop=True), \
        {"tested": len(hdr), "flagged": len(flagged)}


# ── Test 9: Threshold avoidance ────────────────────────────────────────────────
def test_threshold_avoidance(je):
    hdr = je.groupby("je_id").agg(amount=("debit", "sum"), period=("period", "first"),
                                   prepared_by=("prepared_by", "first"),
                                   approved_by=("approved_by", "first")).reset_index()
    flagged = hdr[(hdr["amount"] >= APPROVAL_THRESHOLD - THRESHOLD_BAND) &
                  (hdr["amount"] < APPROVAL_THRESHOLD)]
    return flagged.reset_index(drop=True), {"tested": len(hdr), "flagged": len(flagged)}


# ── Test 10: Benford's Law on JE amounts ──────────────────────────────────────
def test_benford(je):
    amounts = je[je["debit"] > 0]["debit"]
    first_digits = amounts.apply(lambda x: int(str(x).lstrip("0.")[0]) if str(x).lstrip("0.") else None).dropna()
    first_digits = first_digits[(first_digits >= 1) & (first_digits <= 9)]
    observed = first_digits.value_counts(normalize=True).sort_index()
    benford_expected = pd.Series({d: np.log10(1 + 1/d) for d in range(1, 10)})
    comparison = pd.DataFrame({"digit": range(1, 10)})
    comparison["observed_pct"] = comparison["digit"].map(observed).fillna(0)
    comparison["expected_pct"] = comparison["digit"].map(benford_expected)
    comparison["deviation"] = (comparison["observed_pct"] - comparison["expected_pct"]).round(4)
    mad = comparison["deviation"].abs().mean()
    return comparison, {"tested": len(first_digits), "mean_abs_deviation": round(mad, 4)}


# ── Test 11: Duplicate JE detection ───────────────────────────────────────────
def test_duplicates(je):
    lines = je[je["debit"] > 0][["account_id", "debit", "posting_date"]].copy()
    dupes = lines[lines.duplicated(keep=False)]
    summary = (dupes.groupby(["account_id", "debit", "posting_date"])
               .size().reset_index(name="occurrence_count"))
    return summary, {"tested": len(lines), "flagged_groups": len(summary)}


# ── Test 12: Backdating check ─────────────────────────────────────────────────
def test_backdating(je):
    hdr = je.drop_duplicates("je_id").copy()
    hdr["period_end"] = pd.to_datetime(hdr["period"] + "-01") + pd.offsets.MonthEnd(1)
    hdr["days_after_period_end"] = (hdr["created_timestamp"] - hdr["period_end"]).dt.days
    flagged = hdr[hdr["days_after_period_end"] > 10]
    return flagged[["je_id", "period", "posting_date", "created_timestamp",
                     "days_after_period_end", "prepared_by"]].reset_index(drop=True), \
        {"tested": len(hdr), "flagged": len(flagged)}


# ═══════════════════════════════════════════════════════════════════════════════
def run_all_tests(coa=None, je=None, tb=None):
    if coa is None or je is None or tb is None:
        coa, je, tb = load_data()

    results = {}
    results["je_balance"] = test_je_balance(je)
    results["tie_out"] = test_je_to_tb_tieout(je, tb, coa)
    results["tb_balance"] = test_tb_balance(tb)
    results["classification"] = test_classification_consistency(je, coa)
    results["adj_manual"] = test_adjusting_manual_summary(je)
    results["sod"] = test_segregation_of_duties(je)
    results["round_dollar"] = test_round_dollar(je)
    results["weekend_afterhours"] = test_weekend_afterhours(je)
    results["threshold"] = test_threshold_avoidance(je)
    results["benford"] = test_benford(je)
    results["duplicates"] = test_duplicates(je)
    results["backdating"] = test_backdating(je)
    return results, coa, je, tb


if __name__ == "__main__":
    results, coa, je, tb = run_all_tests()
    print("═" * 70)
    print("FINANCIAL REPORTING ANALYTICS — TEST SUMMARY")
    print("═" * 70)
    for name, (df, stats) in results.items():
        print(f"\n▶ {name}")
        print(f"   {stats}")
        if len(df):
            print(df.head(3).to_string(index=False))
