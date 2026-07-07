# ═══════════════════════════════════════════════════════════════════════════════
# generate_coa.py — builds the Chart of Accounts (chart_of_accounts.csv)
# ═══════════════════════════════════════════════════════════════════════════════
import pandas as pd

COA = [
    # account_id, account_name, account_type, account_subtype, normal_balance
    (10000, "Cash and Cash Equivalents",        "Asset",     "Current Asset",       "Debit"),
    (10100, "Petty Cash",                        "Asset",     "Current Asset",       "Debit"),
    (10500, "Accounts Receivable",                "Asset",     "Current Asset",       "Debit"),
    (10600, "Allowance for Doubtful Accounts",    "Asset",     "Current Asset",       "Credit"),
    (11000, "Inventory",                          "Asset",     "Current Asset",       "Debit"),
    (11500, "Prepaid Expenses",                   "Asset",     "Current Asset",       "Debit"),
    (12000, "Property, Plant & Equipment",        "Asset",     "Fixed Asset",         "Debit"),
    (12100, "Accumulated Depreciation",           "Asset",     "Fixed Asset",         "Credit"),
    (12500, "Intangible Assets",                  "Asset",     "Fixed Asset",         "Debit"),
    (13000, "Goodwill",                           "Asset",     "Fixed Asset",         "Debit"),
    (14000, "Long-Term Investments",              "Asset",     "Long-Term Asset",     "Debit"),

    (20000, "Accounts Payable",                   "Liability", "Current Liability",  "Credit"),
    (20500, "Accrued Liabilities",                "Liability", "Current Liability",  "Credit"),
    (21000, "Short-Term Debt",                    "Liability", "Current Liability",  "Credit"),
    (21500, "Income Tax Payable",                 "Liability", "Current Liability",  "Credit"),
    (22000, "Deferred Revenue",                   "Liability", "Current Liability",  "Credit"),
    (25000, "Long-Term Debt",                     "Liability", "Long-Term Liability", "Credit"),
    (25500, "Deferred Tax Liability",              "Liability", "Long-Term Liability", "Credit"),
    (26000, "Lease Liability",                    "Liability", "Long-Term Liability", "Credit"),

    (30000, "Common Stock",                       "Equity",    "Contributed Capital", "Credit"),
    (30500, "Additional Paid-In Capital",         "Equity",    "Contributed Capital", "Credit"),
    (31000, "Retained Earnings",                  "Equity",    "Earned Capital",      "Credit"),
    (31500, "Treasury Stock",                     "Equity",    "Contributed Capital", "Debit"),

    (40000, "Product Revenue",                    "Revenue",   "Operating Revenue",   "Credit"),
    (40500, "Service Revenue",                     "Revenue",   "Operating Revenue",   "Credit"),
    (41000, "Interest Income",                     "Revenue",   "Other Revenue",       "Credit"),
    (41500, "Gain on Sale of Assets",              "Revenue",   "Other Revenue",       "Credit"),

    (50000, "Cost of Goods Sold",                  "Expense",   "COGS",                "Debit"),
    (51000, "Salaries and Wages",                  "Expense",   "Operating Expense",   "Debit"),
    (51500, "Employee Benefits",                   "Expense",   "Operating Expense",   "Debit"),
    (52000, "Rent Expense",                        "Expense",   "Operating Expense",   "Debit"),
    (52500, "Utilities Expense",                   "Expense",   "Operating Expense",   "Debit"),
    (53000, "Depreciation Expense",                "Expense",   "Operating Expense",   "Debit"),
    (53500, "Marketing Expense",                   "Expense",   "Operating Expense",   "Debit"),
    (54000, "Professional Fees",                   "Expense",   "Operating Expense",   "Debit"),
    (54500, "Travel and Entertainment",            "Expense",   "Operating Expense",   "Debit"),
    (55000, "Interest Expense",                    "Expense",   "Other Expense",       "Debit"),
    (55500, "Income Tax Expense",                  "Expense",   "Other Expense",       "Debit"),
    (56000, "Bad Debt Expense",                    "Expense",   "Operating Expense",   "Debit"),
]

def build_coa():
    df = pd.DataFrame(COA, columns=[
        "account_id", "account_name", "account_type", "account_subtype", "normal_balance"
    ])
    df["is_active"] = True
    return df

if __name__ == "__main__":
    df = build_coa()
    df.to_csv("chart_of_accounts.csv", index=False)
    print(f"✅ chart_of_accounts.csv created — {len(df)} accounts")
