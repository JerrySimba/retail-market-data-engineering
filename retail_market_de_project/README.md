# Retail Market Data Engineering Project

A production-style data engineering project for a retail market business. It includes a realistic synthetic dataset, an end-to-end ETL pipeline, data quality framework, analytics marts, SQL models, CI tests, and executive-ready outputs.

## Business context

The project models a multi-branch retail company selling grocery, personal care, home, electronics, and fashion products across Kenyan-style urban and regional markets. The dataset captures 2025 orders, order lines, payments, returns, products, suppliers, stores, customers, inventory, and promotions.

The data is synthetic but built with real retail patterns: seasonality, pay-cycle spikes, promotions, returns by category, mixed payment methods, loyalty tiers, stock exceptions, gross margin calculations, and controlled data quality defects.

## Repository structure

```text
.
├── data/
│   ├── raw/                  # Source retail datasets
│   └── processed/            # Clean dimensions, facts, and marts
├── docs/
│   ├── architecture.png
│   ├── data_dictionary.md
│   ├── monthly_revenue.png
│   └── category_sales.png
├── outputs/
│   ├── data_quality_report.md
│   ├── monthly_revenue_metrics.csv
│   ├── category_performance.csv
│   ├── store_performance.csv
│   └── executive_insights.md
├── sql/
│   └── create_marts.sql
├── src/
│   ├── generate_retail_dataset.py
│   ├── pipeline.py
│   ├── quality_checks.py
│   └── analytics.py
├── tests/
│   └── test_quality_outputs.py
├── requirements.txt
└── README.md
```

## Quick start

```bash
pip install -r requirements.txt
python src/generate_retail_dataset.py
python src/pipeline.py
python src/quality_checks.py
python src/analytics.py
pytest -q
```

## Pipeline design

1. **Ingestion:** CSV source files land in `data/raw/`.
2. **Standardization:** Dates, identifiers, product and store keys, and numeric fields are typed and cleaned.
3. **Data quality:** Duplicate orders, missing prices, orphan keys, invalid inventory, null thresholds, and margin outliers are checked.
4. **Transformation:** Clean dimensions and facts are written to `data/processed/`.
5. **Analytics marts:** Monthly revenue, category performance, and store performance marts are published.
6. **Outputs:** Executive insights, charts, and quality reports are generated in `outputs/` and `docs/`.

## Data quality framework

The project includes checks for:

- Order ID uniqueness
- Unit price completeness
- Order item to order referential integrity
- Order item to product referential integrity
- Customer city null threshold
- Inventory non-negative quantity
- Gross margin range reasonability

Critical failures are intended to block dashboard refresh in production. Warnings are logged and routed for owner review.

## Key outputs

- `outputs/executive_insights.md` — business summary and recommendations
- `outputs/data_quality_report.md` — check results and defect handling
- `outputs/monthly_revenue_metrics.csv` — monthly retail KPI mart
- `outputs/category_performance.csv` — category sales and margin mart
- `docs/architecture.png` — pipeline architecture diagram

## Why this project is portfolio-ready

This is not only analysis. It demonstrates the core data engineering lifecycle: realistic source modelling, reproducible data generation, ETL, data contracts, quality gates, marts, documentation, and automated tests.
