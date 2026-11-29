"""Generates data/egypt_retail_sales.csv (Egypt retail transactions, Jan 2025 - Jun 2026)."""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
dates = pd.date_range("2025-01-01", "2026-06-30", freq="D")
branches = {"Cairo": 1.35, "Alexandria": 1.05, "Giza": 0.95, "New Capital": 0.85, "Mansoura": 0.70}
cats = {  # base daily revenue (EGP), base margin, base marketing ratio
    "Electronics": (9000, 0.22, 0.060), "Home Appliances": (7000, 0.25, 0.050),
    "Groceries": (6500, 0.18, 0.025), "Fashion": (5000, 0.30, 0.080),
    "Beauty & Care": (4200, 0.38, 0.090)}
channels = {"In-Store": 0.55, "Online": 0.30, "Mobile App": 0.15}

rows = []
for d in dates:
    season = 1 + 0.15 * np.sin((d.dayofyear / 365) * 2 * np.pi) + (0.25 if d.month in (3, 4) and d.year == 2025 else 0)
    growth = 1 + 0.14 * ((d - dates[0]).days / 365)
    weekend = 1.15 if d.dayofweek in (4, 5) else 1.0
    for b, bw in branches.items():
        for c, (base, mg, mk) in cats.items():
            for ch, cw in channels.items():
                rev = base * bw * cw * season * growth * weekend * rng.lognormal(0, 0.18)
                margin = mg + rng.normal(0, 0.02)
                if b == "Giza" and c == "Electronics" and d >= pd.Timestamp("2026-01-01") and d < pd.Timestamp("2026-04-01"):
                    margin -= 0.08  # planted Q1-2026 issue for the insight engine
                mkt = rev * mk * rng.uniform(0.7, 1.3)
                rating = np.clip(rng.normal(4.45 - (0.8 if (b == "Giza" and c == "Electronics" and d.year == 2026 and d.month <= 3) else 0), 0.35), 1, 5)
                rows.append((d.date(), b, c, ch, round(rev, 2), round(rev * margin, 2), round(mkt, 2),
                             max(1, int(rev / rng.uniform(150, 900))), round(rating, 2)))

df = pd.DataFrame(rows, columns=["Date", "Branch", "Category", "Channel", "Revenue_EGP",
                                 "Profit_EGP", "Marketing_Spend_EGP", "Units", "Rating"])
out = Path(__file__).parent / "data" / "egypt_retail_sales.csv"
out.parent.mkdir(exist_ok=True)
df.to_csv(out, index=False)
print(df.shape, f"{out.stat().st_size/1e6:.1f} MB")
