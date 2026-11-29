"""Egypt Retail Executive BI Dashboard (BIDM Section 5 - Assignment 3)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Egypt Retail BI", page_icon="📊", layout="wide")

MARGIN_TARGET = 24.0   # % profit-margin target
CSAT_TARGET = 4.0      # minimum acceptable rating


# ---------- Data (relative path + cache) ----------
@st.cache_data
def load_data() -> pd.DataFrame:
    path = Path(__file__).parent / "data" / "egypt_retail_sales.csv"
    df = pd.read_csv(path, parse_dates=["Date"])
    df["YearMonth"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    return df


df = load_data()

# ---------- Sidebar filters (OLAP slice / dice) ----------
st.sidebar.header("🔎 Filters")
dmin, dmax = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)
branches = st.sidebar.multiselect("Branch", sorted(df["Branch"].unique()), default=sorted(df["Branch"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
channels = st.sidebar.multiselect("Channel", sorted(df["Channel"].unique()), default=sorted(df["Channel"].unique()))

# Guard: incomplete date selection (user picked only the start date)
if not (isinstance(date_range, (tuple, list)) and len(date_range) == 2):
    st.warning("Please select both a start and an end date.")
    st.stop()
start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])

mask = (
    df["Date"].between(start, end)
    & df["Branch"].isin(branches)
    & df["Category"].isin(categories)
    & df["Channel"].isin(channels)
)
filtered = df[mask]

# Guard: empty filters -> friendly message, never a traceback
if filtered.empty:
    st.warning("No data matches the current filters. Please widen your selection.")
    st.stop()

# ---------- Header ----------
st.title("📊 Egypt Retail Executive BI Dashboard")
st.caption(f"{start:%d %b %Y} → {end:%d %b %Y}  |  {len(filtered):,} transactions  |  "
           f"{len(branches)} branches · {len(categories)} categories · {len(channels)} channels")

# ---------- KPI cards with context (YoY delta / target) ----------
rev, prof = filtered["Revenue_EGP"].sum(), filtered["Profit_EGP"].sum()
margin = prof / rev * 100
rating = filtered["Rating"].mean()
mkt = filtered["Marketing_Spend_EGP"].sum()
roas = rev / mkt if mkt else 0

prev = df[
    df["Date"].between(start - pd.DateOffset(years=1), end - pd.DateOffset(years=1))
    & df["Branch"].isin(branches) & df["Category"].isin(categories) & df["Channel"].isin(channels)
]
prior_start = start - pd.DateOffset(years=1)
# YoY only when the whole prior-year window exists in the data (otherwise it is misleading)
if prev.empty or prior_start < df["Date"].min():
    rev_delta = prof_delta = None
else:
    p_rev, p_prof = prev["Revenue_EGP"].sum(), prev["Profit_EGP"].sum()
    rev_delta = f"{(rev / p_rev - 1) * 100:+.1f}% YoY"
    prof_delta = f"{(prof / p_prof - 1) * 100:+.1f}% YoY"

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Revenue", f"EGP {rev / 1e6:.2f}M", rev_delta)
k2.metric("Net Profit", f"EGP {prof / 1e6:.2f}M", prof_delta)
k3.metric("Profit Margin", f"{margin:.1f}%", f"{margin - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% target")
k4.metric("Customer Rating", f"{rating:.2f} / 5.0", f"{rating - CSAT_TARGET:+.2f} vs {CSAT_TARGET:.1f} min")
k5.metric("Marketing ROAS", f"{roas:.1f}x")

# ---------- Automated insight engine ----------
combo = (
    filtered.groupby(["Branch", "Category"], as_index=False)
    .agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"), Rating=("Rating", "mean"))
)
combo["Margin"] = combo["Profit"] / combo["Revenue"] * 100
worst = combo.sort_values("Margin").iloc[0]
top_branch = filtered.groupby("Branch")["Revenue_EGP"].sum().sort_values(ascending=False)

st.subheader("💡 Automated Insights")
if worst["Margin"] < MARGIN_TARGET - 8 or worst["Rating"] < CSAT_TARGET:
    st.warning(f"⚠️ Action needed: **{worst['Branch']} — {worst['Category']}** runs at a "
               f"{worst['Margin']:.1f}% margin with a {worst['Rating']:.2f}/5 rating "
               f"(target ≥ {MARGIN_TARGET:.0f}% margin). Investigate pricing, fulfillment and quality.")
else:
    st.success("✅ Every Branch × Category combination is within margin and satisfaction targets.")
st.info(f"🏆 Top performer: **{top_branch.index[0]}** leads with EGP {top_branch.iloc[0] / 1e6:.2f}M "
        f"({top_branch.iloc[0] / rev * 100:.1f}% of revenue).")

# ---------- Visual 1: Trend (dual axis) ----------
monthly = filtered.groupby("YearMonth", as_index=False).agg(
    Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
monthly["Margin_Pct"] = monthly["Profit"] / monthly["Revenue"] * 100

fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
fig_trend.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Revenue"], name="Revenue (EGP)",
                           marker_color="#3B82F6"), secondary_y=False)
fig_trend.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %",
                               mode="lines+markers", line=dict(color="#10B981", width=3)), secondary_y=True)
fig_trend.add_hline(y=MARGIN_TARGET, line_dash="dot", line_color="#F59E0B", secondary_y=True,
                    annotation_text="Margin target")
fig_trend.update_layout(title="Trend: Monthly Revenue vs Profit Margin %", hovermode="x unified",
                        template="plotly_dark", legend=dict(orientation="h", y=-0.2))
fig_trend.update_yaxes(title_text="Revenue (EGP)", secondary_y=False)
fig_trend.update_yaxes(title_text="Margin %", secondary_y=True)

# ---------- Visual 2: Comparison (ranked bar, colored by margin) ----------
cat = filtered.groupby("Category", as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
cat["Margin"] = cat["Profit"] / cat["Revenue"] * 100
cat = cat.sort_values("Revenue")
fig_bar = px.bar(cat, x="Revenue", y="Category", orientation="h", color="Margin",
                 color_continuous_scale="Tealgrn", text_auto=".3s", template="plotly_dark",
                 title="Comparison: Revenue by Category (color = Margin %)")

c1, c2 = st.columns(2)
c1.plotly_chart(fig_trend, width="stretch")
c2.plotly_chart(fig_bar, width="stretch")

# ---------- Visual 3: Relationship (bubble scatter + OLS) ----------
rel = filtered.groupby(["Branch", "Category", "YearMonth"], as_index=False).agg(
    Marketing=("Marketing_Spend_EGP", "sum"), Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
rel["Profit_Size"] = rel["Profit"].clip(lower=1)
fig_scatter = px.scatter(rel, x="Marketing", y="Revenue", size="Profit_Size", color="Category",
                         hover_name="Branch", trendline="ols", template="plotly_dark",
                         title="Relationship: Marketing Spend vs Revenue (bubble = Profit)",
                         labels={"Marketing": "Marketing Spend (EGP)", "Revenue": "Revenue (EGP)"})

# ---------- Visual 4: Drill-down (sunburst) ----------
fig_sun = px.sunburst(filtered, path=["Branch", "Category", "Channel"], values="Revenue_EGP",
                      color="Branch", template="plotly_dark",
                      title="Drill-down: Branch → Category → Channel (click to zoom)")

c3, c4 = st.columns(2)
c3.plotly_chart(fig_scatter, width="stretch")
c4.plotly_chart(fig_sun, width="stretch")

# ---------- Branch scorecard ----------
st.subheader("🏆 Branch Scorecard")
sc = filtered.groupby("Branch").agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"),
                                    CSAT=("Rating", "mean")).reset_index()
sc["Margin_%"] = sc["Profit"] / sc["Revenue"] * 100
sc["Revenue"] = sc["Revenue"] / 1e6
trend = (filtered.groupby(["Branch", "YearMonth"])["Revenue_EGP"].sum().div(1e6)
         .groupby("Branch").apply(lambda s: s.tolist()[-6:]).rename("6-Mo Trend"))
sc = sc.merge(trend, on="Branch").sort_values("Revenue", ascending=False)
st.dataframe(
    sc[["Branch", "Revenue", "Margin_%", "CSAT", "6-Mo Trend"]],
    width="stretch", hide_index=True,
    column_config={
        "Revenue": st.column_config.ProgressColumn("Revenue (EGP M)", format="%.1f", min_value=0,
                                                   max_value=float(sc["Revenue"].max())),
        "Margin_%": st.column_config.NumberColumn("Margin", format="%.1f%%"),
        "CSAT": st.column_config.NumberColumn("CSAT", format="⭐ %.2f"),
        "6-Mo Trend": st.column_config.LineChartColumn("6-Mo Trend"),
    },
)

# ---------- Filtered CSV download ----------
st.download_button("⬇️ Download filtered data (CSV)",
                   data=filtered.drop(columns="YearMonth").to_csv(index=False).encode("utf-8"),
                   file_name="egypt_retail_filtered.csv", mime="text/csv")
