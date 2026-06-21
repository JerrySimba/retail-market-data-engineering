# Data Quality Report

| Check | Status | Observed | Threshold | Detail |
|---|---:|---:|---:|---|
| raw_order_id_uniqueness | WARN | 18 | 0 duplicates | Raw file contains duplicate orders; pipeline deduplicates by latest order_date. |
| raw_unit_price_completeness | PASS | 32 nulls | <=0.5% | Null prices are imputed from product list price during cleaning. |
| referential_integrity_order_items_to_orders | PASS | 0 | 0 | Every order line must link to a valid order. |
| referential_integrity_items_to_products | PASS | 0 | 0 | Every order line must link to a valid product. |
| customer_city_null_threshold | PASS | 0.46% | <=1% | Missing customer city is allowed but monitored; cleaned to Unknown. |
| inventory_non_negative | FAIL | 12 | 0 | Negative on-hand quantity indicates upstream inventory-system error. |
| gross_margin_reasonable_range | PASS | 0 | 0 outliers | Margins outside -30% to 80% require review. |