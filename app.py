"""Superstore Sales Executive BI Dashboard (BIDM Section 5 - Assignment 3).
Real dataset: Superstore Sales (8,399 orders, 2009-2012)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Superstore BI", page_icon="📊", layout="wide")

MARGIN_TARGET = 10.0   # % profit-margin benchmark (company average is ~10.2%)


# ---------- Data (relative path + cache) ----------
@st.cache_data
def load_data() -> pd.DataFrame:
    path = Path(__file__).parent / "data" / "superstore_sales.csv"
    df = pd.read_csv(path, parse_dates=["Date"])
    df["YearMonth"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    return df


df = load_data()

# ---------- Sidebar filters (OLAP slice / dice) ----------
st.sidebar.header("🔎 Filters")
dmin, dmax = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input("Order date range", (dmin, dmax), min_value=dmin, max_value=dmax)
regions = st.sidebar.multiselect("Region", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
categories = st.sidebar.multiselect("Product Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
segments = st.sidebar.multiselect("Customer Segment", sorted(df["Segment"].unique()), default=sorted(df["Segment"].unique()))

if not (isinstance(date_range, (tuple, list)) and len(date_range) == 2):
    st.warning("Please select both a start and an end date.")
    st.stop()
start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])

mask = (
    df["Date"].between(start, end)
    & df["Region"].isin(regions)
    & df["Category"].isin(categories)
    & df["Segment"].isin(segments)
)
filtered = df[mask]

# Guard: empty filters -> friendly message, never a traceback
if filtered.empty:
    st.warning("No data matches the current filters. Please widen your selection.")
    st.stop()

# ---------- Header ----------
st.title("📊 Superstore Executive BI Dashboard")
st.caption(f"{start:%d %b %Y} → {end:%d %b %Y}  |  {len(filtered):,} order lines  |  "
           f"{len(regions)} regions · {len(categories)} categories · {len(segments)} segments")

# ---------- KPI cards with context (YoY delta / target) ----------
sales, profit = filtered["Sales"].sum(), filtered["Profit"].sum()
margin = profit / sales * 100
avg_disc = filtered["Discount"].mean() * 100
ship_pct = filtered["Shipping_Cost"].sum() / sales * 100

prev = df[
    df["Date"].between(start - pd.DateOffset(years=1), end - pd.DateOffset(years=1))
    & df["Region"].isin(regions) & df["Category"].isin(categories) & df["Segment"].isin(segments)
]
# YoY only when the whole prior-year window exists in the data (otherwise misleading)
if prev.empty or start - pd.DateOffset(years=1) < df["Date"].min():
    s_delta = p_delta = None
else:
    s_delta = f"{(sales / prev['Sales'].sum() - 1) * 100:+.1f}% YoY"
    p_delta = f"{(profit / prev['Profit'].sum() - 1) * 100:+.1f}% YoY"

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Sales", f"${sales / 1e6:.2f}M", s_delta)
k2.metric("Net Profit", f"${profit / 1e6:.2f}M", p_delta)
k3.metric("Profit Margin", f"{margin:.1f}%", f"{margin - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% benchmark")
k4.metric("Avg Discount", f"{avg_disc:.1f}%")
k5.metric("Shipping Cost / Sales", f"{ship_pct:.2f}%")

# ---------- Automated insight engine ----------
combo = (filtered.groupby(["Region", "Category"], as_index=False)
         .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")))
combo["Margin"] = combo["Profit"] / combo["Sales"] * 100
worst = combo.sort_values("Margin").iloc[0]
top_region = filtered.groupby("Region")["Sales"].sum().sort_values(ascending=False)

st.subheader("💡 Automated Insights")
if worst["Profit"] < 0:
    st.warning(f"⚠️ Action needed: **{worst['Region']} — {worst['Category']}** is loss-making: "
               f"-${abs(worst["Profit"]):,.0f} profit on ${worst['Sales']:,.0f} sales ({worst['Margin']:.1f}% margin). "
               f"Review pricing, discounts and shipping costs.")
elif worst["Margin"] < MARGIN_TARGET / 2:
    st.warning(f"⚠️ Watch: **{worst['Region']} — {worst['Category']}** margin is only {worst['Margin']:.1f}% "
               f"(benchmark {MARGIN_TARGET:.0f}%).")
else:
    st.success("✅ Every Region × Category combination is profitable and above half of the margin benchmark.")
st.info(f"🏆 Top performer: **{top_region.index[0]}** leads with ${top_region.iloc[0] / 1e6:.2f}M "
        f"({top_region.iloc[0] / sales * 100:.1f}% of sales).")

# ---------- Visual 1: Trend (dual axis) ----------
monthly = filtered.groupby("YearMonth", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
monthly["Margin_Pct"] = monthly["Profit"] / monthly["Sales"] * 100
fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
fig_trend.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Sales"], name="Sales ($)",
                           marker_color="#3B82F6"), secondary_y=False)
fig_trend.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %",
                               mode="lines+markers", line=dict(color="#10B981", width=3)), secondary_y=True)
fig_trend.add_hline(y=MARGIN_TARGET, line_dash="dot", line_color="#F59E0B", secondary_y=True,
                    annotation_text="Benchmark")
fig_trend.update_layout(title="Trend: Monthly Sales vs Profit Margin %", hovermode="x unified",
                        template="plotly_dark", legend=dict(orientation="h", y=-0.2))
fig_trend.update_yaxes(title_text="Sales ($)", secondary_y=False)
fig_trend.update_yaxes(title_text="Margin %", secondary_y=True)

# ---------- Visual 2: Comparison (ranked bar, colored by margin) ----------
cat = filtered.groupby("Region", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
cat["Margin"] = cat["Profit"] / cat["Sales"] * 100
cat = cat.sort_values("Sales")
fig_bar = px.bar(cat, x="Sales", y="Region", orientation="h", color="Margin",
                 color_continuous_scale="Tealgrn", text_auto=".3s", template="plotly_dark",
                 title="Comparison: Sales by Region (color = Margin %)")

c1, c2 = st.columns(2)
c1.plotly_chart(fig_trend, width="stretch")
c2.plotly_chart(fig_bar, width="stretch")

# ---------- Visual 3: Relationship (bubble scatter + OLS) ----------
rel = filtered.groupby(["Region", "Category", "Sub_Category"], as_index=False).agg(
    Sales=("Sales", "sum"), Profit=("Profit", "sum"), Quantity=("Quantity", "sum"))
fig_scatter = px.scatter(rel, x="Sales", y="Profit", size="Quantity", color="Category",
                         hover_name="Sub_Category", hover_data=["Region"], trendline="ols",
                         template="plotly_dark",
                         title="Relationship: Sales vs Profit (bubble = Quantity)")

# ---------- Visual 4: Drill-down (sunburst) ----------
sun = filtered.groupby(["Region", "Category", "Segment"], as_index=False)["Sales"].sum()
fig_sun = px.sunburst(sun, path=["Region", "Category", "Segment"], values="Sales",
                      color="Region", template="plotly_dark",
                      title="Drill-down: Region → Category → Segment (click to zoom)")

c3, c4 = st.columns(2)
c3.plotly_chart(fig_scatter, width="stretch")
c4.plotly_chart(fig_sun, width="stretch")

# ---------- Region scorecard ----------
st.subheader("🏆 Region Scorecard")
sc = filtered.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                                    Discount=("Discount", "mean")).reset_index()
sc["Margin_%"] = sc["Profit"] / sc["Sales"] * 100
sc["Discount"] = sc["Discount"] * 100
sc["Sales"] = sc["Sales"] / 1e6
trend = (filtered.groupby(["Region", "YearMonth"])["Sales"].sum().div(1e6)
         .groupby("Region").apply(lambda s: s.tolist()[-6:]).rename("Recent Trend"))
sc = sc.merge(trend, on="Region").sort_values("Sales", ascending=False)
st.dataframe(
    sc[["Region", "Sales", "Margin_%", "Discount", "Recent Trend"]],
    width="stretch", hide_index=True,
    column_config={
        "Sales": st.column_config.ProgressColumn("Sales ($M)", format="%.2f", min_value=0,
                                                 max_value=float(sc["Sales"].max())),
        "Margin_%": st.column_config.NumberColumn("Margin", format="%.1f%%"),
        "Discount": st.column_config.NumberColumn("Avg Discount", format="%.1f%%"),
        "Recent Trend": st.column_config.LineChartColumn("Last 6 Months"),
    },
)

# ---------- Filtered CSV download ----------
st.download_button("⬇️ Download filtered data (CSV)",
                   data=filtered.drop(columns="YearMonth").to_csv(index=False).encode("utf-8"),
                   file_name="superstore_filtered.csv", mime="text/csv")
