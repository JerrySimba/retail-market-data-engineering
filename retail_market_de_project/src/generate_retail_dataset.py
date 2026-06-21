"""Generate a realistic synthetic retail-market dataset.

The data intentionally includes small controlled quality defects in raw files
(duplicates, nulls, late shipments, invalid inventory records) so the pipeline
and tests demonstrate practical data-engineering handling.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

SEED = 202601
VAT_RATE = 0.16
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

np.random.seed(SEED)

CITIES = [
    ("Nairobi", "Urban", 1.35), ("Mombasa", "Coastal", 1.05), ("Kisumu", "Lake", 0.83),
    ("Nakuru", "Rift", 0.88), ("Eldoret", "Rift", 0.78), ("Thika", "Metro", 0.73),
    ("Machakos", "Eastern", 0.62), ("Meru", "Mt Kenya", 0.60), ("Nyeri", "Mt Kenya", 0.58),
    ("Kakamega", "Western", 0.55), ("Kisii", "Western", 0.54), ("Kitale", "Rift", 0.50),
]
CATEGORIES = {
    "Grocery": ["Staples", "Fresh Produce", "Beverages", "Snacks", "Dairy"],
    "Personal Care": ["Hair Care", "Skin Care", "Oral Care", "Baby Care"],
    "Home & Living": ["Cleaning", "Kitchenware", "Bedding", "Small Appliances"],
    "Electronics": ["Phones", "Accessories", "Audio", "Computing"],
    "Fashion": ["Menswear", "Womenswear", "Footwear", "Kidswear"],
}
BRANDS = ["Amani", "Nova", "Rafiki", "Kifaru", "BluePeak", "Harvest", "SunVale", "MetroChoice", "AfriPure", "SafariLine"]
PAYMENTS = ["M-Pesa", "Card", "Cash", "Voucher", "BuyNowPayLater"]
CHANNELS = ["Store", "Online", "ClickCollect", "Wholesale"]

def ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)


def make_stores(n: int = 24) -> pd.DataFrame:
    rows = []
    for i in range(n):
        city, region, demand = CITIES[i % len(CITIES)]
        rows.append({
            "store_id": f"STR{i+1:03d}",
            "store_name": f"{city} Market Hub {1 + i // len(CITIES)}",
            "city": city,
            "region": region,
            "store_type": np.random.choice(["Flagship", "Mall", "High Street", "Express", "Wholesale"], p=[.08,.24,.35,.26,.07]),
            "opened_date": pd.Timestamp("2017-01-01") + pd.to_timedelta(np.random.randint(0, 2500), unit="D"),
            "floor_space_sqm": int(np.clip(np.random.normal(850 if demand > 1 else 560, 180), 150, 1600)),
            "demand_index": round(demand * np.random.uniform(.85, 1.15), 3),
        })
    return pd.DataFrame(rows)


def make_suppliers(n: int = 60) -> pd.DataFrame:
    rows = []
    for i in range(n):
        rows.append({
            "supplier_id": f"SUP{i+1:03d}",
            "supplier_name": f"{np.random.choice(BRANDS)} Distributors {i+1}",
            "country": np.random.choice(["Kenya", "Uganda", "Tanzania", "China", "India", "South Africa"], p=[.55,.08,.06,.18,.08,.05]),
            "lead_time_days": int(np.random.gamma(3.0, 2.2) + 2),
            "on_time_rate": round(np.random.beta(18, 3), 3),
        })
    return pd.DataFrame(rows)


def make_products(n: int = 720, suppliers: pd.DataFrame | None = None) -> pd.DataFrame:
    supplier_ids = suppliers["supplier_id"].tolist() if suppliers is not None else [f"SUP{i+1:03d}" for i in range(60)]
    rows = []
    cat_names = list(CATEGORIES.keys())
    cat_probs = [.36, .16, .17, .14, .17]
    for i in range(n):
        cat = np.random.choice(cat_names, p=cat_probs)
        sub = np.random.choice(CATEGORIES[cat])
        price_base = {
            "Grocery": np.random.lognormal(5.1, .65),
            "Personal Care": np.random.lognormal(5.6, .55),
            "Home & Living": np.random.lognormal(6.7, .70),
            "Electronics": np.random.lognormal(8.4, .55),
            "Fashion": np.random.lognormal(6.4, .65),
        }[cat]
        price = round(float(np.clip(price_base, 30, 140000)), 2)
        margin = np.random.uniform(.08, .38) if cat != "Electronics" else np.random.uniform(.05, .18)
        cost = round(price * (1 - margin), 2)
        rows.append({
            "sku": f"SKU{i+1:05d}",
            "product_name": f"{np.random.choice(BRANDS)} {sub} Item {i+1}",
            "category": cat,
            "subcategory": sub,
            "brand": np.random.choice(BRANDS),
            "supplier_id": np.random.choice(supplier_ids),
            "unit_cost": cost,
            "list_price": price,
            "tax_rate": VAT_RATE,
            "active": np.random.choice([True, False], p=[.96,.04]),
        })
    return pd.DataFrame(rows)


def make_customers(n: int = 12000) -> pd.DataFrame:
    start = pd.Timestamp("1955-01-01").value // 10**9
    end = pd.Timestamp("2006-12-31").value // 10**9
    birth_dates = pd.to_datetime(np.random.randint(start, end, n), unit="s").normalize()
    rows = []
    for i in range(n):
        city, region, _ = CITIES[np.random.randint(0, len(CITIES))]
        rows.append({
            "customer_id": f"CUS{i+1:06d}",
            "signup_date": pd.Timestamp("2019-01-01") + pd.to_timedelta(np.random.randint(0, 2550), unit="D"),
            "birth_date": birth_dates[i],
            "gender": np.random.choice(["Female", "Male", "Undisclosed"], p=[.51,.47,.02]),
            "city": city,
            "region": region,
            "loyalty_tier": np.random.choice(["Bronze", "Silver", "Gold", "Platinum"], p=[.58,.27,.12,.03]),
            "customer_segment": np.random.choice(["Value", "Mainstream", "Premium", "Business"], p=[.42,.38,.14,.06]),
            "marketing_opt_in": np.random.choice([True, False], p=[.68,.32]),
        })
    df = pd.DataFrame(rows)
    # controlled raw defect: a small number of null cities
    ix = np.random.choice(df.index, size=55, replace=False)
    df.loc[ix, "city"] = None
    return df


def seasonal_multiplier(date: pd.Timestamp) -> float:
    month = date.month
    weekend = 1.22 if date.weekday() >= 5 else 1.0
    pay_cycle = 1.16 if date.day in list(range(25, 32)) + list(range(1, 6)) else 1.0
    holiday = 1.35 if month in [11, 12] else (1.18 if month in [1, 8] else 1.0)
    return weekend * pay_cycle * holiday


def make_transactions(stores: pd.DataFrame, products: pd.DataFrame, customers: pd.DataFrame, n_orders: int = 30000) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    date_weights = np.array([seasonal_multiplier(d) for d in dates])
    date_weights = date_weights / date_weights.sum()
    store_weights = stores["demand_index"].values / stores["demand_index"].sum()
    cat_boost = products["category"].map({"Grocery": 4.5, "Personal Care": 2.1, "Home & Living": 1.7, "Fashion": 1.5, "Electronics": .85}).values
    price_drag = 1 / np.sqrt(products["list_price"].values)
    sku_weights = cat_boost * price_drag
    sku_weights = sku_weights / sku_weights.sum()
    cust_weights = customers["loyalty_tier"].map({"Bronze":1.0,"Silver":1.5,"Gold":2.2,"Platinum":3.2}).values
    cust_weights = cust_weights / cust_weights.sum()

    orders = []
    items = []
    payments = []
    returns = []
    for i in range(n_orders):
        order_id = f"ORD{i+1:08d}"
        order_date = pd.Timestamp(np.random.choice(dates, p=date_weights))
        store = stores.iloc[np.random.choice(stores.index.values, p=store_weights)]
        customer_id = np.random.choice(customers["customer_id"].values, p=cust_weights) if np.random.rand() > .07 else None
        channel = np.random.choice(CHANNELS, p=[.68,.16,.10,.06])
        n_lines = int(np.random.choice([1,2,3,4,5,6,7], p=[.36,.28,.17,.10,.05,.025,.015]))
        skus = np.random.choice(products.index, size=n_lines, replace=False, p=sku_weights)
        gross_total = 0.0
        net_total = 0.0
        tax_total = 0.0
        discount_total = 0.0
        for ln, pidx in enumerate(skus, start=1):
            prod = products.loc[pidx]
            qty = int(np.random.choice([1,2,3,4,5,6,8,10,12], p=[.55,.22,.09,.05,.025,.02,.015,.01,.02]))
            unit_price = float(prod["list_price"] * np.random.uniform(.96, 1.04))
            promo_flag = bool(np.random.rand() < (.19 if order_date.month in [11,12,1,8] else .11))
            discount_rate = float(np.random.choice([0,.05,.10,.15,.20,.25], p=[.10,.28,.30,.18,.10,.04]) if promo_flag else 0)
            gross = qty * unit_price
            discount = gross * discount_rate
            taxable = gross - discount
            tax = taxable * float(prod["tax_rate"])
            line_total = taxable + tax
            gross_total += gross
            discount_total += discount
            tax_total += tax
            net_total += line_total
            line_id = f"{order_id}-{ln:02d}"
            items.append({
                "order_id": order_id,
                "line_id": line_id,
                "sku": prod["sku"],
                "quantity": qty,
                "unit_price": round(unit_price, 2),
                "unit_cost": float(prod["unit_cost"]),
                "discount_rate": round(discount_rate, 3),
                "discount_amount": round(discount, 2),
                "tax_amount": round(tax, 2),
                "line_total": round(line_total, 2),
                "promo_flag": promo_flag,
            })
            ret_prob = {"Electronics":.055,"Fashion":.075,"Home & Living":.035,"Personal Care":.018,"Grocery":.006}[prod["category"]]
            if np.random.rand() < ret_prob:
                returns.append({
                    "return_id": f"RET{len(returns)+1:07d}",
                    "order_id": order_id,
                    "line_id": line_id,
                    "return_date": pd.Timestamp(order_date) + pd.to_timedelta(np.random.randint(1, 28), unit="D"),
                    "reason": np.random.choice(["Damaged", "Wrong Size", "Changed Mind", "Late Delivery", "Defective", "Expired"], p=[.18,.22,.20,.13,.20,.07]),
                    "refund_amount": round(line_total * np.random.uniform(.75, 1.0), 2),
                })
        delivery_fee = round(float(np.random.choice([0,120,180,250,350], p=[.68,.10,.10,.08,.04])), 2) if channel != "Store" else 0.0
        orders.append({
            "order_id": order_id,
            "order_date": pd.Timestamp(order_date),
            "store_id": store["store_id"],
            "customer_id": customer_id,
            "channel": channel,
            "order_status": np.random.choice(["Completed", "Cancelled", "Fulfilled Late"], p=[.955,.018,.027]),
            "gross_amount": round(gross_total, 2),
            "discount_amount": round(discount_total, 2),
            "tax_amount": round(tax_total, 2),
            "delivery_fee": delivery_fee,
            "net_amount": round(net_total + delivery_fee, 2),
            "currency": "KES",
        })
        payments.append({
            "payment_id": f"PAY{i+1:08d}",
            "order_id": order_id,
            "payment_date": pd.Timestamp(order_date) + pd.to_timedelta(np.random.randint(0, 2), unit="D"),
            "payment_method": np.random.choice(PAYMENTS, p=[.54,.20,.18,.04,.04]),
            "payment_status": np.random.choice(["Captured", "Failed", "Refund Pending"], p=[.976,.012,.012]),
            "amount": round(net_total + delivery_fee, 2),
        })
    orders_df = pd.DataFrame(orders)
    items_df = pd.DataFrame(items)
    payments_df = pd.DataFrame(payments)
    returns_df = pd.DataFrame(returns)
    # controlled raw defects
    dup = orders_df.sample(18, random_state=SEED)
    orders_df = pd.concat([orders_df, dup], ignore_index=True)
    items_df.loc[items_df.sample(32, random_state=SEED+1).index, "unit_price"] = np.nan
    return orders_df, items_df, payments_df, returns_df


def make_inventory(stores: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    rows = []
    sample_skus = products.sample(360, random_state=SEED)["sku"].tolist()
    for _, s in stores.iterrows():
        for sku in sample_skus:
            on_hand = int(max(0, np.random.normal(48, 28)))
            rows.append({
                "snapshot_date": "2025-12-31",
                "store_id": s["store_id"],
                "sku": sku,
                "on_hand_qty": on_hand,
                "reorder_point": int(np.random.choice([8, 12, 20, 35, 50], p=[.22,.28,.26,.16,.08])),
                "safety_stock_qty": int(np.random.choice([5, 8, 12, 20], p=[.25,.35,.28,.12])),
            })
    df = pd.DataFrame(rows)
    df.loc[df.sample(12, random_state=SEED).index, "on_hand_qty"] = -3  # quality defect
    return df


def make_promotions(products: pd.DataFrame) -> pd.DataFrame:
    rows = []
    periods = [
        ("Back to School", "2025-01-04", "2025-01-25", ["Fashion", "Electronics", "Home & Living"]),
        ("Easter Deals", "2025-04-10", "2025-04-22", ["Grocery", "Personal Care"]),
        ("Mid Year Mega Sale", "2025-06-20", "2025-07-05", ["Home & Living", "Electronics"]),
        ("Back to School 2", "2025-08-05", "2025-08-28", ["Fashion", "Grocery", "Electronics"]),
        ("Black Friday", "2025-11-18", "2025-12-02", ["Electronics", "Fashion", "Home & Living"]),
        ("Festive Basket", "2025-12-10", "2025-12-31", ["Grocery", "Personal Care", "Fashion"]),
    ]
    for i, (name, start, end, cats) in enumerate(periods, start=1):
        eligible = products[products["category"].isin(cats)].sample(55, random_state=SEED+i)
        for _, p in eligible.iterrows():
            rows.append({
                "promotion_id": f"PRM{i:03d}",
                "promotion_name": name,
                "sku": p["sku"],
                "start_date": start,
                "end_date": end,
                "discount_rate": float(np.random.choice([.05,.10,.15,.20,.25,.30], p=[.15,.28,.25,.18,.10,.04])),
                "campaign_channel": np.random.choice(["SMS", "WhatsApp", "In-store", "Social", "Email"], p=[.22,.26,.25,.18,.09]),
            })
    return pd.DataFrame(rows)


def main() -> None:
    ensure_dirs()
    suppliers = make_suppliers()
    stores = make_stores()
    products = make_products(suppliers=suppliers)
    customers = make_customers()
    orders, order_items, payments, returns = make_transactions(stores, products, customers)
    inventory = make_inventory(stores, products)
    promotions = make_promotions(products)
    datasets = {
        "stores.csv": stores,
        "suppliers.csv": suppliers,
        "products.csv": products,
        "customers.csv": customers,
        "orders.csv": orders,
        "order_items.csv": order_items,
        "payments.csv": payments,
        "returns.csv": returns,
        "inventory_snapshot.csv": inventory,
        "promotions.csv": promotions,
    }
    for name, df in datasets.items():
        df.to_csv(RAW_DIR / name, index=False)
    print(f"Generated {len(datasets)} raw files in {RAW_DIR}")

if __name__ == "__main__":
    main()
