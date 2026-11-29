# 📊 Superstore Executive BI Dashboard

Interactive BI dashboard (BIDM – Section 5, Assignment 3) built with **Streamlit + Plotly + Pandas** on a **real public retail dataset**.

🔗 **Live app:** https://bidm-bi-app-tmx3lzmzcrk3yzcseruhiw.streamlit.app/

📸 **Screenshot:**

<img width="1360" height="597" alt="Screenshot" src="https://github.com/user-attachments/assets/b9378554-7c26-46ae-b6c1-6cd74a5569cb" />


## Dataset
**Superstore Sales** – a real, widely used retail dataset (source: `curran/data` on GitHub, also on Kaggle).
8,399 order lines · Jan 2009 – Sep 2012 · 8 regions · 3 categories · 4 customer segments.
Stored at `data/superstore_sales.csv` (cleaned columns: Order_ID, Date, Region, Province, Segment, Category, Sub_Category, Ship_Mode, Quantity, Sales, Discount, Shipping_Cost, Profit).

## Features
- 4 sidebar filters (Date, Region, Product Category, Customer Segment) with empty-state handling
- 5 KPI cards with YoY deltas / benchmark (Sales, Profit, Margin, Avg Discount, Shipping Cost ratio)
- 4 interactive Plotly visuals: dual-axis trend, ranked bar, bubble scatter + OLS, sunburst drill-down
- Region scorecard with progress bars + sparklines
- Automated insight callout + filtered CSV download
- Relative paths + `@st.cache_data`, custom dark theme (`.streamlit/config.toml`)

## Run locally
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Project structure
```
app.py · requirements.txt · .gitignore · README.md · screenshot.png
.streamlit/config.toml · data/superstore_sales.csv
```

## 3 Actionable Business Recommendations
1. **Fix Furniture profitability:** Furniture earns only ~2.3% margin versus ~14–15% for Technology and Office Supplies. Tables (−5.2%) and Bookcases (−4.1%) are loss-making – review pricing, discounts and supplier cost.
2. **Review Nunavut – Office Supplies and the West region:** Nunavut Office Supplies loses money (−8.1% margin) and the West region, the biggest by sales ($3.6M), has a below-average margin (8.3% vs 10.2% overall). Audit discounts and shipping costs there.
3. **Shift volume from Delivery Truck to Air:** Delivery Truck carries $6.2M of sales at only 4.3% margin, versus 14.7% on Regular Air. Also prioritize Small Business and Corporate customers (11.3% / 10.9% margin) over Home Office (8.9%).

## Deploy (Streamlit Community Cloud)
Push to GitHub → share.streamlit.io → Create app → repo, branch `main`, file `app.py` → Deploy.
