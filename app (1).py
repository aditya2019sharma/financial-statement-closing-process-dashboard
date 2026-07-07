# ═══════════════════════════════════════════════════════════════════════════════
# FINANCIAL REPORTING ANALYTICS — app.py
# Run: streamlit run app.py
# Requires: chart_of_accounts.csv, journal_entries.csv, trial_balance.csv
# (generate them first: python generate_coa.py && python generate_je.py && python generate_tb.py)
# ═══════════════════════════════════════════════════════════════════════════════
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from tests_engine import run_all_tests

st.set_page_config(page_title="Financial Reporting Analytics", page_icon="📒",
                    layout="wide", initial_sidebar_state="expanded")

# ── THEME ──────────────────────────────────────────────────────────────────────
C_BG, C_CARD, C_TEXT, C_MUTED = "#0f172a", "#1e293b", "#f1f5f9", "#94a3b8"
C_GREEN, C_RED, C_AMBER, C_BLUE = "#22c55e", "#ef4444", "#f59e0b", "#818cf8"

st.markdown("""
<style>
.stApp { background-color: #0f172a; color: #f1f5f9; }
section[data-testid="stSidebar"] { background-color: #1e293b; }
.kpi-card { background:#1e293b;border:1px solid #334155;border-radius:12px;
            padding:18px 20px;text-align:center;height:100%; }
.kpi-label { font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.08em;margin-bottom:6px; }
.kpi-value { font-size:26px;font-weight:700;color:#f1f5f9;line-height:1.1; }
.kpi-sub   { font-size:11px;color:#64748b;margin-top:4px; }
.section-header { font-size:11px;font-weight:600;color:#64748b;text-transform:uppercase;
                   letter-spacing:.1em;margin:22px 0 10px;border-bottom:1px solid #1e293b;padding-bottom:6px; }
.test-card { background:#1e293b;border-radius:10px;padding:16px;margin-bottom:10px;
             border-left:4px solid; }
.test-title { font-size:13px;font-weight:700;color:#f1f5f9; }
.test-desc  { font-size:11px;color:#94a3b8;margin-top:2px; }
.pass-badge { color:#22c55e;font-weight:700;font-size:12px; }
.fail-badge { color:#ef4444;font-weight:700;font-size:12px; }
</style>
""", unsafe_allow_html=True)

# ── LOAD + RUN TESTS ────────────────────────────────────────────────────────────
@st.cache_data
def load_and_run():
    return run_all_tests()

try:
    results, coa, je, tb = load_and_run()
except FileNotFoundError:
    st.error("❌ Data files not found. Run: `python generate_coa.py && python generate_je.py "
             "&& python generate_tb.py` first.")
    st.stop()

def dark_fig(fig, height=360):
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                       font=dict(color=C_TEXT, size=12), margin=dict(l=10, r=10, t=30, b=10),
                       legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
                       xaxis=dict(gridcolor="#1e293b", linecolor="#334155"),
                       yaxis=dict(gridcolor="#1e293b", linecolor="#334155"))
    return fig

def kpi(label, value, sub=None, color=None):
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f"""<div class="kpi-card"><div class="kpi-label">{label}</div>
    <div class="kpi-value" style="color:{color or C_TEXT}">{value}</div>{sub_html}</div>"""

def test_card(title, desc, tested, flagged, color):
    status = "✅ PASS" if flagged == 0 else f"⚠️ {flagged} FLAGGED"
    badge_cls = "pass-badge" if flagged == 0 else "fail-badge"
    st.markdown(f"""
    <div class="test-card" style="border-color:{color}">
        <div style="display:flex;justify-content:space-between;align-items:center">
            <div><div class="test-title">{title}</div><div class="test-desc">{desc}</div></div>
            <div class="{badge_cls}">{status}</div>
        </div>
        <div style="font-size:11px;color:#64748b;margin-top:6px">Tested: {tested:,}</div>
    </div>""", unsafe_allow_html=True)

# ── SIDEBAR ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📒 Financial Reporting Analytics")
    st.markdown("---")
    chapter = st.radio("Navigate", [
        "1 · Executive Summary",
        "2 · JE & TB Integrity",
        "3 · Classification & Adjusting Entries",
        "4 · Risk & Fraud Indicators",
        "5 · Drill-Down Explorer",
    ], label_visibility="collapsed")
    st.markdown("---")
    total_flagged = sum(stats.get("flagged", 0) for _, stats in
                         [results["je_balance"], results["tie_out"], results["tb_balance"],
                          results["sod"], results["round_dollar"], results["weekend_afterhours"],
                          results["threshold"], results["backdating"]])
    st.markdown(f"<div style='font-size:11px;color:#64748b'>JE lines<br>"
                f"<b style='color:#f1f5f9'>{len(je):,}</b></div>", unsafe_allow_html=True)
    st.markdown(f"<div style='font-size:11px;color:#64748b;margin-top:8px'>Unique journal entries<br>"
                f"<b style='color:#f1f5f9'>{je['je_id'].nunique():,}</b></div>", unsafe_allow_html=True)
    st.markdown(f"<div style='font-size:11px;color:#64748b;margin-top:8px'>Total items flagged<br>"
                f"<b style='color:#ef4444'>{total_flagged:,}</b></div>", unsafe_allow_html=True)
    st.markdown("---")
    st.caption("Synthetic data · FY2024 · Audit analytics demo")


# ══════════════════════════════════════════════════════════════════════════════
# CH 1 — EXECUTIVE SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
if chapter == "1 · Executive Summary":
    st.markdown("## Financial Reporting Test Results — FY2024")
    st.markdown(f"<div style='color:{C_MUTED};font-size:13px;margin-bottom:20px'>"
                f"12 automated tests across journal entries, trial balance, and chart of accounts</div>",
                unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(kpi("Journal Entry Lines", f"{len(je):,}"), unsafe_allow_html=True)
    c2.markdown(kpi("Unique JEs", f"{je['je_id'].nunique():,}"), unsafe_allow_html=True)
    c3.markdown(kpi("GL Accounts", f"{len(coa)}"), unsafe_allow_html=True)
    c4.markdown(kpi("Periods Covered", f"{tb['period'].nunique()}", sub="FY2024, monthly"),
                unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">Test Results Overview</div>', unsafe_allow_html=True)

    test_meta = [
        ("JE Balance Test", "Each entry's debits equal its credits", results["je_balance"][1], C_RED),
        ("JE → TB Tie-Out", "Account activity reconciles to trial balance", results["tie_out"][1], C_RED),
        ("TB Balance Test", "Total debits equal total credits per period", results["tb_balance"][1], C_RED),
        ("Classification Consistency", "Accounts consistently mapped to type/subtype", results["classification"][1], C_AMBER),
        ("Segregation of Duties", "No entry both prepared and approved by the same person", results["sod"][1], C_AMBER),
        ("Round-Dollar Entries", "Entries in suspiciously round amounts", results["round_dollar"][1], C_AMBER),
        ("Weekend / After-Hours", "Entries posted outside normal business hours", results["weekend_afterhours"][1], C_BLUE),
        ("Threshold Avoidance", "Entries just under the approval limit", results["threshold"][1], C_AMBER),
        ("Duplicate Entries", "Same account / amount / date posted more than once", results["duplicates"][1], C_RED),
        ("Backdating Check", "Entries created long after their period closed", results["backdating"][1], C_RED),
    ]
    cols = st.columns(2)
    for i, (title, desc, stats, color) in enumerate(test_meta):
        flagged = stats.get("flagged", stats.get("flagged_groups", 0))
        tested = stats.get("tested", 0)
        with cols[i % 2]:
            test_card(title, desc, tested, flagged, color)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">Flagged Items by Test</div>', unsafe_allow_html=True)
    chart_df = pd.DataFrame([
        {"test": t, "flagged": s.get("flagged", s.get("flagged_groups", 0))}
        for t, _, s, _ in test_meta
    ]).sort_values("flagged", ascending=True)
    fig = px.bar(chart_df, x="flagged", y="test", orientation="h",
                 color="flagged", color_continuous_scale=["#334155", C_RED])
    fig.update_coloraxes(showscale=False)
    st.plotly_chart(dark_fig(fig, height=380), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# CH 2 — JE & TB INTEGRITY
# ══════════════════════════════════════════════════════════════════════════════
elif chapter == "2 · JE & TB Integrity":
    st.markdown("## Core Integrity Tests")
    st.markdown(f"<div style='color:{C_MUTED};font-size:13px;margin-bottom:20px'>"
                f"The foundational checks every general ledger must pass</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-header">2.1 · JE Balance Test — Debits Must Equal Credits Per Entry</div>',
                unsafe_allow_html=True)
    df, stats = results["je_balance"]
    st.markdown(f"Tested **{stats['tested']:,}** unique journal entries — "
                f"**{stats['flagged']}** do not balance (debit ≠ credit).")
    if len(df):
        st.dataframe(df.style.format({"total_debit": "${:,.2f}", "total_credit": "${:,.2f}", "diff": "${:,.2f}"}),
                     use_container_width=True, height=280)

    st.markdown("---")
    st.markdown('<div class="section-header">2.2 · JE → Trial Balance Tie-Out</div>', unsafe_allow_html=True)
    df, stats = results["tie_out"]
    st.markdown(f"Tested **{stats['tested']:,}** account/period combinations — "
                f"**{stats['flagged']}** don't tie to their JE roll-forward.")
    if len(df):
        st.dataframe(df.style.format({"expected_activity": "${:,.2f}", "reported_activity": "${:,.2f}",
                                       "tie_out_diff": "${:,.2f}"}), use_container_width=True, height=200)
    else:
        st.info("All account/period combinations tie out cleanly.")

    st.markdown("---")
    st.markdown('<div class="section-header">2.3 · Trial Balance — Total Debits vs Credits by Period</div>',
                unsafe_allow_html=True)
    df, stats = results["tb_balance"]
    fig = go.Figure()
    tbg = tb.groupby("period").agg(total_debit=("debit_activity", "sum"),
                                    total_credit=("credit_activity", "sum")).reset_index()
    fig.add_trace(go.Bar(name="Total Debit", x=tbg["period"], y=tbg["total_debit"], marker_color=C_BLUE))
    fig.add_trace(go.Bar(name="Total Credit", x=tbg["period"], y=tbg["total_credit"], marker_color=C_GREEN))
    fig.update_layout(barmode="group", yaxis_title="$")
    st.plotly_chart(dark_fig(fig), use_container_width=True)
    st.markdown(f"**{stats['flagged']}** of **{stats['tested']}** periods show a debit/credit imbalance.")
    if len(df):
        st.dataframe(df.style.format({"total_debit": "${:,.2f}", "total_credit": "${:,.2f}", "diff": "${:,.2f}"}),
                     use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# CH 3 — CLASSIFICATION & ADJUSTING ENTRIES
# ══════════════════════════════════════════════════════════════════════════════
elif chapter == "3 · Classification & Adjusting Entries":
    st.markdown("## Chart of Accounts & Entry-Type Analysis")
    st.markdown(f"<div style='color:{C_MUTED};font-size:13px;margin-bottom:20px'>"
                f"Are accounts consistently classified? How much activity is manual vs. automated?</div>",
                unsafe_allow_html=True)

    st.markdown('<div class="section-header">3.1 · Account Classification Consistency</div>', unsafe_allow_html=True)
    df, stats = results["classification"]
    st.markdown(f"**{stats['flagged']}** account(s) posted with a type that doesn't match "
                f"the current Chart of Accounts — a sign of CoA drift or a stale mapping.")
    if len(df):
        st.dataframe(df.style.format({"total_amount": "${:,.2f}"}), use_container_width=True)
    else:
        st.info("No classification mismatches found.")

    st.markdown("---")
    st.markdown('<div class="section-header">3.2 · Entry Type Composition</div>', unsafe_allow_html=True)
    summary, clustering = results["adj_manual"]
    col1, col2 = st.columns([1, 1.4])
    with col1:
        fig = px.pie(summary, names="entry_type", values="total_amount", hole=0.5,
                     color_discrete_sequence=[C_BLUE, C_AMBER, C_GREEN, "#334155"])
        st.plotly_chart(dark_fig(fig, height=320), use_container_width=True)
    with col2:
        st.dataframe(summary.style.format({"total_amount": "${:,.2f}", "avg_amount": "${:,.2f}"}),
                     use_container_width=True, height=200)

    st.markdown("---")
    st.markdown('<div class="section-header">3.3 · Non-Standard Entry Volume by Month (Period-End Clustering)</div>',
                unsafe_allow_html=True)
    fig = px.bar(clustering, x="period", y="count", color_discrete_sequence=[C_AMBER])
    fig.update_layout(yaxis_title="Adjusting / Manual / Reclass entries")
    st.plotly_chart(dark_fig(fig, height=300), use_container_width=True)
    st.caption("A spike in manual/adjusting entries in specific months can indicate period-end pressure "
               "or manual intervention risk.")


# ══════════════════════════════════════════════════════════════════════════════
# CH 4 — RISK & FRAUD INDICATORS
# ══════════════════════════════════════════════════════════════════════════════
elif chapter == "4 · Risk & Fraud Indicators":
    st.markdown("## Behavioral & Statistical Risk Indicators")
    st.markdown(f"<div style='color:{C_MUTED};font-size:13px;margin-bottom:20px'>"
                f"Patterns that don't break the ledger, but warrant investigation</div>",
                unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(kpi("SoD Violations", results["sod"][1]["flagged"], color=C_RED), unsafe_allow_html=True)
    c2.markdown(kpi("Round-Dollar Entries", results["round_dollar"][1]["flagged"], color=C_AMBER), unsafe_allow_html=True)
    c3.markdown(kpi("Off-Hours Postings", results["weekend_afterhours"][1]["flagged"], color=C_BLUE), unsafe_allow_html=True)
    c4.markdown(kpi("Threshold Avoidance", results["threshold"][1]["flagged"], color=C_AMBER), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Segregation of Duties", "Round-Dollar", "Weekend/After-Hours",
        "Threshold Avoidance", "Benford's Law", "Duplicates & Backdating"
    ])

    with tab1:
        df, stats = results["sod"]
        st.markdown(f"**{stats['flagged']}** entries were both prepared and approved by the same person.")
        top_people = df["prepared_by"].value_counts().reset_index()
        top_people.columns = ["person", "violation_count"]
        fig = px.bar(top_people.head(10), x="violation_count", y="person", orientation="h",
                     color_discrete_sequence=[C_RED])
        st.plotly_chart(dark_fig(fig, height=280), use_container_width=True)
        st.dataframe(df, use_container_width=True, height=250)

    with tab2:
        df, stats = results["round_dollar"]
        st.markdown(f"**{stats['flagged']}** of **{stats['tested']:,}** entries are round-dollar amounts "
                    f"(multiples of ${1000:,}).")
        st.dataframe(df.style.format({"amount": "${:,.2f}"}), use_container_width=True, height=300)

    with tab3:
        df, stats = results["weekend_afterhours"]
        st.markdown(f"**{stats['flagged']}** entries were posted on a weekend or created outside 7am–7pm.")
        st.dataframe(df, use_container_width=True, height=300)

    with tab4:
        df, stats = results["threshold"]
        st.markdown(f"**{stats['flagged']}** entries fall just under the ${APPROVAL_THRESHOLD:,} "
                    f"approval threshold — a common sign of deliberate threshold-splitting."
                    if (APPROVAL_THRESHOLD := 10_000) else "")
        fig = px.histogram(df, x="amount", nbins=20, color_discrete_sequence=[C_AMBER])
        fig.add_vline(x=APPROVAL_THRESHOLD, line_dash="dash", line_color=C_RED,
                      annotation_text="Approval threshold")
        st.plotly_chart(dark_fig(fig, height=280), use_container_width=True)
        st.dataframe(df.style.format({"amount": "${:,.2f}"}), use_container_width=True, height=250)

    with tab5:
        df, stats = results["benford"]
        st.markdown(f"Mean absolute deviation from Benford's Law: **{stats['mean_abs_deviation']}** "
                    f"(rule of thumb: > 0.02–0.03 warrants a closer look).")
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Observed", x=df["digit"], y=df["observed_pct"], marker_color=C_BLUE))
        fig.add_trace(go.Scatter(name="Benford Expected", x=df["digit"], y=df["expected_pct"],
                                  mode="lines+markers", line=dict(color=C_AMBER, width=3)))
        fig.update_layout(xaxis_title="Leading Digit", yaxis_title="Frequency", barmode="group")
        st.plotly_chart(dark_fig(fig, height=320), use_container_width=True)

    with tab6:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Duplicate entries** (same account/amount/date)")
            df, stats = results["duplicates"]
            st.markdown(f"{stats['flagged_groups']} duplicate group(s) found.")
            st.dataframe(df.style.format({"debit": "${:,.2f}"}), use_container_width=True, height=280)
        with col2:
            st.markdown("**Backdated entries** (created 10+ days after period close)")
            df, stats = results["backdating"]
            st.markdown(f"{stats['flagged']} of {stats['tested']} entries flagged.")
            st.dataframe(df, use_container_width=True, height=280)


# ══════════════════════════════════════════════════════════════════════════════
# CH 5 — DRILL-DOWN EXPLORER
# ══════════════════════════════════════════════════════════════════════════════
elif chapter == "5 · Drill-Down Explorer":
    st.markdown("## Raw Data Explorer")
    st.markdown(f"<div style='color:{C_MUTED};font-size:13px;margin-bottom:20px'>"
                f"Filter and inspect the underlying JE, TB, and CoA data directly</div>",
                unsafe_allow_html=True)

    data_choice = st.selectbox("Dataset", ["Journal Entries", "Trial Balance", "Chart of Accounts"])

    if data_choice == "Journal Entries":
        c1, c2, c3 = st.columns(3)
        period_f = c1.multiselect("Period", sorted(je["period"].unique()))
        type_f = c2.multiselect("Entry Type", sorted(je["entry_type"].unique()))
        acct_f = c3.multiselect("Account ID", sorted(je["account_id"].unique()))
        d = je.copy()
        if period_f: d = d[d["period"].isin(period_f)]
        if type_f: d = d[d["entry_type"].isin(type_f)]
        if acct_f: d = d[d["account_id"].isin(acct_f)]
        st.dataframe(d, use_container_width=True, height=500)
        st.caption(f"{len(d):,} rows")

    elif data_choice == "Trial Balance":
        c1, c2 = st.columns(2)
        period_f = c1.multiselect("Period", sorted(tb["period"].unique()))
        acct_f = c2.multiselect("Account ID", sorted(tb["account_id"].unique()))
        d = tb.copy()
        if period_f: d = d[d["period"].isin(period_f)]
        if acct_f: d = d[d["account_id"].isin(acct_f)]
        st.dataframe(d, use_container_width=True, height=500)
        st.caption(f"{len(d):,} rows")

    else:
        st.dataframe(coa, use_container_width=True, height=500)
        st.caption(f"{len(coa):,} accounts")
