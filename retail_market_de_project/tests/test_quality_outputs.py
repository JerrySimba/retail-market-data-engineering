from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

def test_monthly_revenue_has_12_months():
    df = pd.read_csv(ROOT / "outputs" / "monthly_revenue_metrics.csv")
    assert df["order_month"].nunique() == 12
    assert (df["revenue"] > 0).all()

def test_referential_integrity_processed_items_orders():
    orders = pd.read_csv(ROOT / "data" / "processed" / "fact_orders.csv")
    items = pd.read_csv(ROOT / "data" / "processed" / "fact_order_items.csv")
    assert set(items["order_id"]).issubset(set(orders["order_id"]))

def test_quality_results_exist():
    df = pd.read_csv(ROOT / "outputs" / "data_quality_results.csv")
    assert {"check", "status", "observed", "threshold"}.issubset(df.columns)
    assert len(df) >= 5
