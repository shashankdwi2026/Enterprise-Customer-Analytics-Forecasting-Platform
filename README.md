# Enterprise Customer Analytics & Forecasting Platform

<img width="553" height="215" alt="image" src="https://github.com/user-attachments/assets/003a0d50-1f31-4851-9ecd-b7f45a5d7b10" />


An end-to-end e-commerce analytics portfolio project covering synthetic enterprise data generation, dataset audit, PySpark ETL, gold-layer feature engineering, churn prediction, sales forecasting, inventory recommendations, and an interactive Streamlit dashboard.

## Business Objective

The platform helps an e-commerce company understand customer behavior, increase sales, reduce churn, optimize inventory, forecast future demand, and improve marketing campaign decisions.

## Architecture

```text
Raw CSV Data
  -> Data Audit and Business Rule Validation
  -> PySpark Silver ETL
  -> Gold Analytical Tables
  -> Churn and Sales Forecast Models
  -> Streamlit Executive Dashboard
```

## Project Structure

```text
app/                    Streamlit dashboard
configs/                Project configuration
data/raw/               Generated source CSVs
data/silver/            Cleaned PySpark parquet tables
data/gold/              Business-ready analytical CSVs
data/rejected/          Invalid records from ETL
docs/audit/             Data inventory and validation reports
outputs/models/         Model metrics and scoring outputs
outputs/reports/        Pipeline manifests and summaries
scripts/                PowerShell runners
src/features/           Gold layer and feature engineering
src/models/             ML and forecasting scripts
src/pipelines/          Data generation and ETL scripts
```

## Quick Start

Run the full project pipeline:

```powershell
.\scripts\run_pipeline.ps1
```

Run the optional PySpark silver ETL:

```powershell
pip install -r requirements-spark.txt
.\scripts\run_silver_etl.ps1
```

PySpark is separated into `requirements-spark.txt` because the wheel is large. Install it only on a machine with enough free disk space.

Launch the dashboard:

```powershell
.\scripts\run_dashboard.ps1
```

If PowerShell blocks scripts on your machine, use:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_dashboard.ps1
```

## Generate Raw Data

From this folder:

```powershell
python src\generate_enterprise_ecommerce_data.py --profile portfolio
```

Profiles:

- `starter`: smaller data for quick testing
- `portfolio`: around 1.8M rows across all tables
- `large`: larger local-machine stress test

The generated files are written to `data/raw`.

The project already includes a generated portfolio-scale raw dataset.

## Tables

Dimension tables:

- `dim_customers.csv`
- `dim_products.csv`
- `dim_categories.csv`
- `dim_suppliers.csv`
- `dim_date.csv`
- `dim_locations.csv`
- `dim_marketing_campaigns.csv`
- `dim_payment_methods.csv`
- `dim_shipping_methods.csv`
- `dim_devices.csv`

Fact tables:

- `fact_orders.csv`
- `fact_order_items.csv`
- `fact_payments.csv`
- `fact_shipping.csv`
- `fact_returns.csv`
- `fact_inventory.csv`
- `fact_website_clicks.csv`
- `fact_product_reviews.csv`
- `fact_customer_support.csv`

Supporting documentation:

- `docs/data_dictionary.csv`
- `docs/data_quality_issues.csv`

Audit outputs:

- `docs/audit/data_inventory.csv`
- `docs/audit/business_rule_validation.csv`
- `docs/audit/dataset_audit_report.md`

Gold outputs:

- `data/gold/executive_kpis.csv`
- `data/gold/monthly_sales.csv`
- `data/gold/category_sales.csv`
- `data/gold/region_sales.csv`
- `data/gold/customer_360.csv`
- `data/gold/customer_segments.csv`
- `data/gold/churn_predictions.csv`
- `data/gold/sales_forecast.csv`
- `data/gold/inventory_recommendations.csv`
- `data/gold/campaign_performance.csv`

## Notes

The raw data intentionally contains controlled quality issues such as duplicates, invalid quantities, invalid delivery dates, negative inventory, invalid review ratings, and payment mismatches. These issues are used to demonstrate realistic data validation and cleaning.
