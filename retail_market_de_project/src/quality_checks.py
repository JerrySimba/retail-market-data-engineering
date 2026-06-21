"""Practical retail data quality checks with fail/warn/pass output."""
from __future__ import annotations
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

def pct(n, d): return round(float(n / d), 4) if d else 0.0

def check(name, passed, severity, observed, threshold, detail):
    return {"check": name, "status": "PASS" if passed else severity, "observed": observed, "threshold": threshold, "detail": detail}

def main() -> None:
    orders_raw = pd.read_csv(RAW / "orders.csv")
    order_items_raw = pd.read_csv(RAW / "order_items.csv")
    customers_raw = pd.read_csv(RAW / "customers.csv")
    inventory_raw = pd.read_csv(RAW / "inventory_snapshot.csv")
    orders = pd.read_csv(PROCESSED / "fact_orders.csv")
    items = pd.read_csv(PROCESSED / "fact_order_items.csv")
    products = pd.read_csv(PROCESSED / "dim_product.csv")
    customers = pd.read_csv(PROCESSED / "dim_customer.csv")
    inventory = pd.read_csv(PROCESSED / "fact_inventory.csv")

    results = []
    dup_orders = int(orders_raw.duplicated("order_id").sum())
    results.append(check("raw_order_id_uniqueness", dup_orders == 0, "WARN", dup_orders, "0 duplicates", "Raw file contains duplicate orders; pipeline deduplicates by latest order_date."))

    missing_price = int(order_items_raw["unit_price"].isna().sum())
    results.append(check("raw_unit_price_completeness", pct(missing_price, len(order_items_raw)) <= .005, "WARN", f"{missing_price} nulls", "<=0.5%", "Null prices are imputed from product list price during cleaning."))

    orphan_items = int((~items["order_id"].isin(orders["order_id"])).sum())
    results.append(check("referential_integrity_order_items_to_orders", orphan_items == 0, "FAIL", orphan_items, "0", "Every order line must link to a valid order."))

    orphan_products = int((~items["sku"].isin(products["sku"])).sum())
    results.append(check("referential_integrity_items_to_products", orphan_products == 0, "FAIL", orphan_products, "0", "Every order line must link to a valid product."))

    null_customer_city = int(customers_raw["city"].isna().sum())
    results.append(check("customer_city_null_threshold", pct(null_customer_city, len(customers_raw)) <= .01, "WARN", f"{pct(null_customer_city, len(customers_raw))*100:.2f}%", "<=1%", "Missing customer city is allowed but monitored; cleaned to Unknown."))

    negative_inventory = int((inventory_raw["on_hand_qty"] < 0).sum())
    results.append(check("inventory_non_negative", negative_inventory == 0, "FAIL", negative_inventory, "0", "Negative on-hand quantity indicates upstream inventory-system error."))

    margin_bounds = int(((items["gross_margin_pct"] < -.30) | (items["gross_margin_pct"] > .80)).sum())
    results.append(check("gross_margin_reasonable_range", margin_bounds == 0, "WARN", margin_bounds, "0 outliers", "Margins outside -30% to 80% require review."))

    df = pd.DataFrame(results)
    OUT.mkdir(exist_ok=True, parents=True)
    df.to_csv(OUT / "data_quality_results.csv", index=False)
    markdown = ["# Data Quality Report", "", "| Check | Status | Observed | Threshold | Detail |", "|---|---:|---:|---:|---|"]
    for r in results:
        markdown.append(f"| {r['check']} | {r['status']} | {r['observed']} | {r['threshold']} | {r['detail']} |")
    (OUT / "data_quality_report.md").write_text("\n".join(markdown))
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
