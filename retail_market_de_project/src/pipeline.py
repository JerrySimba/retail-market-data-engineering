"""Retail market ETL pipeline: raw CSVs -> validated analytics-ready marts."""
from __future__ import annotations
from pathlib import Path
import json
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

DATE_COLS = {
    "orders": ["order_date"],
    "payments": ["payment_date"],
    "returns": ["return_date"],
    "customers": ["signup_date", "birth_date"],
    "stores": ["opened_date"],
    "inventory_snapshot": ["snapshot_date"],
    "promotions": ["start_date", "end_date"],
}

def read_csv(name: str) -> pd.DataFrame:
    kwargs = {}
    key = name.replace('.csv','')
    if key in DATE_COLS:
        kwargs["parse_dates"] = DATE_COLS[key]
    return pd.read_csv(RAW / name, **kwargs)

def load_raw() -> dict[str, pd.DataFrame]:
    return {p.stem: read_csv(p.name) for p in RAW.glob("*.csv")}

def clean_dimensions(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    stores = raw["stores"].drop_duplicates("store_id").copy()
    stores["city"] = stores["city"].str.title()

    products = raw["products"].drop_duplicates("sku").copy()
    products["margin_pct"] = (products["list_price"] - products["unit_cost"]) / products["list_price"]
    products["margin_pct"] = products["margin_pct"].round(4)

    customers = raw["customers"].drop_duplicates("customer_id").copy()
    customers["city"] = customers["city"].fillna("Unknown").str.title()
    customers["customer_age_2025"] = ((pd.Timestamp("2025-12-31") - customers["birth_date"]).dt.days / 365.25).astype(int)
    customers["age_band"] = pd.cut(
        customers["customer_age_2025"], bins=[0,24,34,44,54,64,120],
        labels=["18-24","25-34","35-44","45-54","55-64","65+"]
    ).astype(str)

    suppliers = raw["suppliers"].drop_duplicates("supplier_id").copy()
    return {"dim_store": stores, "dim_product": products, "dim_customer": customers, "dim_supplier": suppliers}

def clean_facts(raw: dict[str, pd.DataFrame], dims: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    valid_stores = set(dims["dim_store"]["store_id"])
    valid_skus = set(dims["dim_product"]["sku"])
    valid_customers = set(dims["dim_customer"]["customer_id"])

    orders = raw["orders"].sort_values("order_date").drop_duplicates("order_id", keep="last").copy()
    orders = orders[orders["store_id"].isin(valid_stores)]
    orders["customer_id"] = orders["customer_id"].where(orders["customer_id"].isin(valid_customers), pd.NA)
    orders["order_month"] = orders["order_date"].dt.to_period("M").astype(str)

    items = raw["order_items"].drop_duplicates("line_id").copy()
    items = items[items["order_id"].isin(orders["order_id"])]
    items = items[items["sku"].isin(valid_skus)]
    price_lookup = dims["dim_product"].set_index("sku")["list_price"]
    items["unit_price"] = items["unit_price"].fillna(items["sku"].map(price_lookup))
    items["gross_line_amount"] = items["quantity"] * items["unit_price"]
    items["gross_margin_amount"] = (items["unit_price"] - items["unit_cost"]) * items["quantity"] - items["discount_amount"]
    items["gross_margin_pct"] = np.where(items["line_total"] > 0, items["gross_margin_amount"] / items["line_total"], 0)

    payments = raw["payments"].drop_duplicates("payment_id").copy()
    payments = payments[payments["order_id"].isin(orders["order_id"])]

    returns = raw["returns"].drop_duplicates("return_id").copy()
    returns = returns[returns["line_id"].isin(items["line_id"])]

    inventory = raw["inventory_snapshot"].drop_duplicates(["snapshot_date", "store_id", "sku"]).copy()
    inventory = inventory[inventory["store_id"].isin(valid_stores) & inventory["sku"].isin(valid_skus)]
    inventory["inventory_status"] = np.select(
        [inventory["on_hand_qty"] < 0, inventory["on_hand_qty"] <= inventory["reorder_point"], inventory["on_hand_qty"] <= inventory["safety_stock_qty"]],
        ["Invalid", "Reorder", "Safety Stock"], default="Healthy"
    )

    return {"fact_orders": orders, "fact_order_items": items, "fact_payments": payments, "fact_returns": returns, "fact_inventory": inventory}

def build_marts(dims: dict[str, pd.DataFrame], facts: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    orders = facts["fact_orders"]
    items = facts["fact_order_items"]
    returns = facts["fact_returns"]
    products = dims["dim_product"]
    stores = dims["dim_store"]

    monthly = orders.groupby("order_month", as_index=False).agg(
        orders=("order_id", "nunique"),
        revenue=("net_amount", "sum"),
        customers=("customer_id", "nunique"),
        avg_order_value=("net_amount", "mean"),
    )
    return_amount = returns.merge(items[["line_id", "order_id"]], on=["line_id", "order_id"], how="left") \
                           .merge(orders[["order_id", "order_month"]], on="order_id", how="left") \
                           .groupby("order_month", as_index=False).agg(refunds=("refund_amount", "sum"), returns=("return_id", "nunique"))
    monthly = monthly.merge(return_amount, on="order_month", how="left").fillna({"refunds":0,"returns":0})
    monthly["net_revenue_after_refunds"] = monthly["revenue"] - monthly["refunds"]
    monthly["return_rate"] = monthly["returns"] / monthly["orders"]
    monthly["avg_order_value"] = monthly["avg_order_value"].round(2)

    item_enriched = items.merge(products[["sku","category","subcategory","brand"]], on="sku", how="left") \
                         .merge(orders[["order_id","order_month","store_id","channel"]], on="order_id", how="left") \
                         .merge(stores[["store_id","city","region","store_type"]], on="store_id", how="left")
    category = item_enriched.groupby(["order_month", "category"], as_index=False).agg(
        units=("quantity", "sum"),
        sales=("line_total", "sum"),
        margin=("gross_margin_amount", "sum"),
    )
    category["margin_pct"] = (category["margin"] / category["sales"]).replace([np.inf, -np.inf], 0).fillna(0)

    store = orders.merge(stores[["store_id","city","region","store_type"]], on="store_id", how="left") \
                  .groupby(["order_month","store_id","city","region","store_type"], as_index=False).agg(
                      orders=("order_id","nunique"), revenue=("net_amount","sum"), avg_order_value=("net_amount","mean"))
    return {"mart_monthly_revenue": monthly, "mart_category_performance": category, "mart_store_performance": store}

def write_outputs(dims: dict[str, pd.DataFrame], facts: dict[str, pd.DataFrame], marts: dict[str, pd.DataFrame]) -> None:
    PROCESSED.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    for name, df in {**dims, **facts, **marts}.items():
        df.to_csv(PROCESSED / f"{name}.csv", index=False)
    marts["mart_monthly_revenue"].to_csv(OUT / "monthly_revenue_metrics.csv", index=False)
    marts["mart_category_performance"].to_csv(OUT / "category_performance.csv", index=False)
    marts["mart_store_performance"].to_csv(OUT / "store_performance.csv", index=False)
    summary = {
        "raw_files": len(list(RAW.glob('*.csv'))),
        "orders_cleaned": int(facts["fact_orders"].shape[0]),
        "order_lines_cleaned": int(facts["fact_order_items"].shape[0]),
        "total_revenue": float(marts["mart_monthly_revenue"]["revenue"].sum()),
        "total_returns": int(facts["fact_returns"].shape[0]),
    }
    (OUT / "pipeline_run_summary.json").write_text(json.dumps(summary, indent=2))

def main() -> None:
    raw = load_raw()
    dims = clean_dimensions(raw)
    facts = clean_facts(raw, dims)
    marts = build_marts(dims, facts)
    write_outputs(dims, facts, marts)
    print("Pipeline completed. Processed tables written to data/processed and outputs.")

if __name__ == "__main__":
    main()
