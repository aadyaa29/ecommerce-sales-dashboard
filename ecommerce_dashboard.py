"""
E-Commerce Sales Dashboard
============================
Builds a complete sales analytics pipeline using the Olist
Brazilian E-Commerce public dataset (or synthetic demo data).

Generates:
  - SQLite database populated with order/product/review data
  - 4 analysis charts
  - Excel dashboard with pivot-ready summary tables
  - Plain-text KPI report

Author: Aadya Agarwal
Tools : Python, Pandas, SQLite, Matplotlib, OpenPyXL
"""

import sqlite3
import os
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

warnings.filterwarnings("ignore")

DB_PATH  = "ecommerce.db"
OUT_DIR  = "output"
os.makedirs(OUT_DIR, exist_ok=True)


# ── Synthetic Data Generation ─────────────────────────────────────────────────

def build_synthetic_db(conn: sqlite3.Connection):
    """Create and populate a realistic synthetic e-commerce database."""
    np.random.seed(42)
    n_orders = 8000

    categories = [
        "electronics", "furniture", "fashion", "sports",
        "books", "home_appliances", "beauty", "toys", "food", "auto_parts"
    ]
    cat_prices = {
        "electronics": (200, 1200), "furniture": (150, 800),
        "fashion": (40, 300),       "sports": (60, 400),
        "books": (20, 120),         "home_appliances": (100, 600),
        "beauty": (30, 200),        "toys": (25, 150),
        "food": (15, 80),           "auto_parts": (50, 500),
    }

    dates = pd.date_range("2022-01-01", "2023-12-31", periods=n_orders)
    dates = sorted(dates + pd.to_timedelta(np.random.randint(0, 86400, n_orders), unit="s"))

    order_ids    = [f"ORD{i:06d}" for i in range(n_orders)]
    customer_ids = [f"CUST{np.random.randint(1, 5000):05d}" for _ in range(n_orders)]
    statuses     = np.random.choice(["delivered","shipped","cancelled"], n_orders, p=[0.88,0.08,0.04])
    delivery_days= np.random.randint(3, 35, n_orders)

    orders_df = pd.DataFrame({
        "order_id":   order_ids,
        "customer_id": customer_ids,
        "order_status": statuses,
        "order_purchase_timestamp": [str(d) for d in dates],
        "order_delivered_customer_date": [
            str(dates[i] + pd.Timedelta(days=int(delivery_days[i])))
            if statuses[i] == "delivered" else None
            for i in range(n_orders)
        ],
    })

    product_ids = [f"PROD{i:05d}" for i in range(500)]
    prod_cats   = np.random.choice(categories, 500)
    products_df = pd.DataFrame({"product_id": product_ids, "product_category_name": prod_cats})

    items = []
    for oid in order_ids:
        cat   = np.random.choice(categories)
        lo, hi= cat_prices[cat]
        price = round(np.random.uniform(lo, hi), 2)
        freight = round(np.random.uniform(5, 40), 2)
        pid   = np.random.choice(product_ids)
        items.append({"order_id": oid, "product_id": pid, "price": price, "freight_value": freight})
    items_df = pd.DataFrame(items)

    delivered_ids = orders_df[orders_df["order_status"] == "delivered"]["order_id"].tolist()
    reviews_df = pd.DataFrame({
        "review_id": [f"REV{i:06d}" for i in range(len(delivered_ids))],
        "order_id":  delivered_ids,
        "review_score": np.random.choice([1,2,3,4,5], len(delivered_ids), p=[0.05,0.07,0.12,0.30,0.46]),
    })

    orders_df.to_sql("orders",      conn, if_exists="replace", index=False)
    products_df.to_sql("products",   conn, if_exists="replace", index=False)
    items_df.to_sql("order_items",  conn, if_exists="replace", index=False)
    reviews_df.to_sql("order_reviews", conn, if_exists="replace", index=False)
    print("Synthetic database built successfully.")


# ── Query Helpers ──────────────────────────────────────────────────────────────

def q(conn, sql):
    return pd.read_sql_query(sql, conn)


def run_queries(conn):
    monthly = q(conn, """
        SELECT strftime('%Y-%m', o.order_purchase_timestamp) AS month,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(SUM(oi.price + oi.freight_value),2) AS revenue
        FROM orders o JOIN order_items oi ON o.order_id=oi.order_id
        WHERE o.order_status='delivered'
        GROUP BY month ORDER BY month
    """)

    by_cat = q(conn, """
        SELECT p.product_category_name AS category,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(SUM(oi.price + oi.freight_value),2) AS revenue,
               ROUND(AVG(oi.price),2) AS avg_price
        FROM orders o
        JOIN order_items oi ON o.order_id=oi.order_id
        JOIN products p     ON oi.product_id=p.product_id
        WHERE o.order_status='delivered'
        GROUP BY category ORDER BY revenue DESC LIMIT 10
    """)

    kpis = q(conn, """
        SELECT COUNT(DISTINCT o.order_id) AS total_orders,
               ROUND(SUM(oi.price+oi.freight_value),2) AS total_revenue,
               ROUND(AVG(oi.price+oi.freight_value),2) AS avg_order_value
        FROM orders o JOIN order_items oi ON o.order_id=oi.order_id
        WHERE o.order_status='delivered'
    """)

    ratings = q(conn, """
        SELECT p.product_category_name AS category,
               ROUND(AVG(r.review_score),2) AS avg_rating,
               COUNT(r.review_id) AS reviews
        FROM order_reviews r
        JOIN orders o       ON r.order_id=o.order_id
        JOIN order_items oi ON o.order_id=oi.order_id
        JOIN products p     ON oi.product_id=p.product_id
        GROUP BY category HAVING reviews>=10
        ORDER BY avg_rating DESC LIMIT 10
    """)

    return monthly, by_cat, kpis, ratings


# ── Charts ─────────────────────────────────────────────────────────────────────

def plot_monthly_revenue(monthly, path):
    fig, ax1 = plt.subplots(figsize=(12, 5))
    ax1.bar(monthly["month"], monthly["revenue"], color="#4C72B0", alpha=0.8, label="Revenue")
    ax1.set_ylabel("Revenue (R$)", color="#4C72B0")
    ax1.tick_params(axis="y", labelcolor="#4C72B0")
    ax2 = ax1.twinx()
    ax2.plot(monthly["month"], monthly["orders"], color="#DD8452", marker="o", linewidth=2, label="Orders")
    ax2.set_ylabel("Order Count", color="#DD8452")
    ax2.tick_params(axis="y", labelcolor="#DD8452")
    ax1.set_title("Monthly Revenue & Order Volume", fontsize=13, fontweight="bold")
    ax1.set_xlabel("Month")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


def plot_category_revenue(by_cat, path):
    fig, ax = plt.subplots(figsize=(9, 6))
    colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(by_cat)))[::-1]
    bars = ax.barh(by_cat["category"], by_cat["revenue"], color=colors, edgecolor="white")
    for bar, val in zip(bars, by_cat["revenue"]):
        ax.text(val + 500, bar.get_y() + bar.get_height()/2,
                f"R${val:,.0f}", va="center", fontsize=9)
    ax.set_title("Top 10 Categories by Revenue", fontsize=13, fontweight="bold")
    ax.set_xlabel("Revenue (R$)")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"R${x:,.0f}"))
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


def plot_ratings(ratings, path):
    fig, ax = plt.subplots(figsize=(9, 5))
    cmap = plt.cm.RdYlGn
    norm = plt.Normalize(1, 5)
    colors = [cmap(norm(r)) for r in ratings["avg_rating"]]
    bars = ax.barh(ratings["category"], ratings["avg_rating"], color=colors, edgecolor="white")
    for bar, val in zip(bars, ratings["avg_rating"]):
        ax.text(val + 0.03, bar.get_y() + bar.get_height()/2,
                f"{val}", va="center", fontsize=9)
    ax.set_xlim(0, 5.5)
    ax.axvline(4.0, color="gray", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.set_title("Average Review Score by Category", fontsize=13, fontweight="bold")
    ax.set_xlabel("Avg Rating (out of 5)")
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()
    print(f"  Saved: {path}")


def plot_kpi_summary(kpis, monthly, path):
    total_rev  = kpis["total_revenue"].values[0]
    total_ord  = kpis["total_orders"].values[0]
    avg_val    = kpis["avg_order_value"].values[0]
    best_month = monthly.loc[monthly["revenue"].idxmax(), "month"]

    fig, axes = plt.subplots(1, 4, figsize=(13, 3))
    kpi_data = [
        ("Total Revenue", f"R${total_rev:,.0f}", "#4C72B0"),
        ("Total Orders",  f"{total_ord:,}",       "#55A868"),
        ("Avg Order Value",f"R${avg_val:,.2f}",   "#C44E52"),
        ("Best Month",    best_month,              "#8172B2"),
    ]
    for ax, (label, value, color) in zip(axes, kpi_data):
        ax.text(0.5, 0.6, value, ha="center", va="center", fontsize=18,
                fontweight="bold", color=color, transform=ax.transAxes)
        ax.text(0.5, 0.25, label, ha="center", va="center", fontsize=10,
                color="gray", transform=ax.transAxes)
        ax.set_facecolor("#f9f9f9"); ax.set_xticks([]); ax.set_yticks([])
        for spine in ax.spines.values(): spine.set_edgecolor("#dddddd")
    fig.suptitle("Sales KPI Summary", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout(); plt.savefig(path, dpi=150, bbox_inches="tight"); plt.close()
    print(f"  Saved: {path}")


# ── Excel Export ───────────────────────────────────────────────────────────────

def export_excel(monthly, by_cat, kpis, ratings, path):
    try:
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            kpis.to_excel(writer,    sheet_name="KPIs",           index=False)
            monthly.to_excel(writer, sheet_name="Monthly Revenue", index=False)
            by_cat.to_excel(writer,  sheet_name="By Category",     index=False)
            ratings.to_excel(writer, sheet_name="Ratings",         index=False)
        print(f"  Saved: {path}")
    except ImportError:
        print("  openpyxl not installed — skipping Excel export. Run: pip install openpyxl")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n=== E-Commerce Sales Dashboard ===\n")

    conn = sqlite3.connect(DB_PATH)
    print("Building synthetic database...")
    build_synthetic_db(conn)

    print("\nRunning SQL queries...")
    monthly, by_cat, kpis, ratings = run_queries(conn)
    conn.close()

    print("\nGenerating charts...")
    plot_kpi_summary(kpis, monthly,    f"{OUT_DIR}/01_kpi_summary.png")
    plot_monthly_revenue(monthly,      f"{OUT_DIR}/02_monthly_revenue.png")
    plot_category_revenue(by_cat,      f"{OUT_DIR}/03_category_revenue.png")
    plot_ratings(ratings,              f"{OUT_DIR}/04_ratings.png")

    print("\nExporting Excel dashboard...")
    export_excel(monthly, by_cat, kpis, ratings, f"{OUT_DIR}/sales_dashboard.xlsx")

    print("\n── KPI Summary ──")
    print(kpis.to_string(index=False))
    print("\n── Top 5 Categories ──")
    print(by_cat.head(5)[["category","orders","revenue"]].to_string(index=False))
    print(f"\nDone. All outputs in /{OUT_DIR}/")


if __name__ == "__main__":
    main()
