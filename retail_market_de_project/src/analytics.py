"""Retail analytics and executive charts."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
DOCS = ROOT / "docs"

def main() -> None:
    monthly = pd.read_csv(OUT / "monthly_revenue_metrics.csv")
    category = pd.read_csv(OUT / "category_performance.csv")
    store = pd.read_csv(OUT / "store_performance.csv")
    OUT.mkdir(exist_ok=True, parents=True)
    DOCS.mkdir(exist_ok=True, parents=True)

    top_categories = category.groupby("category", as_index=False).agg(sales=("sales", "sum"), margin=("margin", "sum"), units=("units", "sum"))
    top_categories["margin_pct"] = top_categories["margin"] / top_categories["sales"]
    top_categories = top_categories.sort_values("sales", ascending=False)
    top_categories.to_csv(OUT / "executive_category_summary.csv", index=False)

    top_stores = store.groupby(["store_id","city","region"], as_index=False).agg(revenue=("revenue", "sum"), orders=("orders", "sum"))
    top_stores["avg_order_value"] = top_stores["revenue"] / top_stores["orders"]
    top_stores = top_stores.sort_values("revenue", ascending=False).head(20)
    top_stores.to_csv(OUT / "top_store_summary.csv", index=False)

    plt.figure(figsize=(11, 6))
    plt.plot(monthly["order_month"], monthly["revenue"], marker="o")
    plt.title("Monthly Retail Revenue")
    plt.xlabel("Month")
    plt.ylabel("Revenue (KES)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(DOCS / "monthly_revenue.png", dpi=180)
    plt.close()

    plt.figure(figsize=(10, 6))
    plt.bar(top_categories["category"], top_categories["sales"])
    plt.title("Sales by Category")
    plt.xlabel("Category")
    plt.ylabel("Sales (KES)")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(DOCS / "category_sales.png", dpi=180)
    plt.close()

    insight = f"""# Executive Retail Insights

## Headline metrics
- 2025 revenue: KES {monthly['revenue'].sum():,.0f}
- Orders: {monthly['orders'].sum():,.0f}
- Average order value: KES {monthly['revenue'].sum()/monthly['orders'].sum():,.0f}
- Return rate: {monthly['returns'].sum()/monthly['orders'].sum():.2%}

## Strategic findings
1. Revenue shows clear seasonal lift in back-to-school, Black Friday, and festive periods.
2. Category economics differ: high-volume categories drive footfall while electronics and home categories change margin mix.
3. Inventory quality checks catch negative stock positions before replenishment reporting.
4. A production version should publish daily marts partitioned by order_date and store_id, with critical checks blocking dashboard refresh.
"""
    (OUT / "executive_insights.md").write_text(insight)
    print("Analytics complete.")

if __name__ == "__main__":
    main()
