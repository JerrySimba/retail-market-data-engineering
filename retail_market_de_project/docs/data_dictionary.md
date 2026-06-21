# Data Dictionary

## Raw inputs

| File | Grain | Purpose |
|---|---|---|
| `orders.csv` | One row per order | Retail order header, channel, status, financial totals |
| `order_items.csv` | One row per order line | SKU, quantity, unit economics, discounts, tax, promotions |
| `payments.csv` | One row per payment attempt | Payment method, status, captured amount |
| `returns.csv` | One row per returned line | Return reason and refund amount |
| `products.csv` | One row per SKU | Category, supplier, list price, unit cost, tax rate |
| `customers.csv` | One row per customer | Demographics, loyalty tier, region, marketing preference |
| `stores.csv` | One row per store | Location, store type, demand index |
| `suppliers.csv` | One row per supplier | Lead time and reliability attributes |
| `inventory_snapshot.csv` | One row per store-SKU snapshot | On-hand quantity and reorder logic |
| `promotions.csv` | One row per promotion-SKU | Campaign dates, channels, and discount rates |

## Processed marts

| Table | Description |
|---|---|
| `fact_orders` | Deduplicated order fact table with order month partition field |
| `fact_order_items` | Cleaned order lines with margin fields and imputed missing prices |
| `fact_inventory` | Validated inventory snapshot with inventory status classification |
| `mart_monthly_revenue` | Monthly revenue, orders, customers, AOV, returns and refund metrics |
| `mart_category_performance` | Monthly category units, sales, margin, and margin percentage |
| `mart_store_performance` | Store-month revenue, orders, and AOV by city and region |

## Known raw data quality defects intentionally injected

- Duplicate order headers.
- Missing unit prices in a small number of order lines.
- Missing customer city values.
- Negative inventory positions.

The pipeline either fixes non-critical issues or flags critical issues in `outputs/data_quality_report.md`.
