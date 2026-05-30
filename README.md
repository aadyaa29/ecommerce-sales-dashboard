# E-Commerce Sales Dashboard (SQL + Python + Excel)

A complete sales analytics pipeline for e-commerce data — from raw SQL queries to charts and an Excel dashboard that any business stakeholder can use.

## What this project does

- Creates a structured SQLite database from e-commerce order/product/review data
- Runs 8 SQL queries for key business KPIs (revenue, growth, churn, delivery)
- Generates 4 charts covering monthly trends, category performance, and ratings
- Exports a multi-sheet Excel file ready for pivot tables and stakeholder sharing

## Outputs

| File | Description |
|------|-------------|
| `output/01_kpi_summary.png` | Top-line KPI cards |
| `output/02_monthly_revenue.png` | Revenue & order volume over time |
| `output/03_category_revenue.png` | Top 10 categories by revenue |
| `output/04_ratings.png` | Avg review score by category |
| `output/sales_dashboard.xlsx` | Excel file with 4 summary sheets |

## SQL queries included (`queries.sql`)

1. Total revenue & order count
2. Monthly revenue trend
3. Revenue by product category
4. Top 10 customers by spend
5. Month-over-month growth %
6. Delivery time distribution
7. Average review score by category
8. Repeat vs one-time customers

## How to run

```bash
pip install pandas numpy matplotlib openpyxl
python ecommerce_dashboard.py
```

The script builds a synthetic database automatically — no external data download needed.

## Tools used

`Python` · `SQL (SQLite)` · `Pandas` · `Matplotlib` · `OpenPyXL` · `Excel`
