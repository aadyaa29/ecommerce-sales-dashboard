-- ============================================================
-- E-Commerce Sales Analytics — SQL Queries
-- Author : Aadya Agarwal
-- Dataset: Brazilian E-Commerce (Olist) — public dataset
-- ============================================================
-- Run these queries in SQLite, PostgreSQL, or MySQL.
-- The Python script (ecommerce_dashboard.py) auto-creates
-- and populates the SQLite database for you.
-- ============================================================


-- ── 1. Total Revenue & Order Count ───────────────────────────────────────────

SELECT
    COUNT(DISTINCT o.order_id)            AS total_orders,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS total_revenue,
    ROUND(AVG(oi.price + oi.freight_value), 2) AS avg_order_value
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered';


-- ── 2. Monthly Revenue Trend ──────────────────────────────────────────────────

SELECT
    strftime('%Y-%m', o.order_purchase_timestamp) AS month,
    COUNT(DISTINCT o.order_id)                    AS orders,
    ROUND(SUM(oi.price + oi.freight_value), 2)    AS revenue
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY month
ORDER BY month;


-- ── 3. Revenue by Product Category ───────────────────────────────────────────

SELECT
    p.product_category_name                    AS category,
    COUNT(DISTINCT o.order_id)                 AS orders,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS revenue,
    ROUND(AVG(oi.price), 2)                    AS avg_item_price
FROM orders o
JOIN order_items oi  ON o.order_id  = oi.order_id
JOIN products p      ON oi.product_id = p.product_id
WHERE o.order_status = 'delivered'
GROUP BY category
ORDER BY revenue DESC
LIMIT 10;


-- ── 4. Top 10 Customers by Spend ──────────────────────────────────────────────

SELECT
    o.customer_id,
    COUNT(DISTINCT o.order_id)                 AS total_orders,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS total_spend
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY o.customer_id
ORDER BY total_spend DESC
LIMIT 10;


-- ── 5. Month-over-Month Revenue Growth ───────────────────────────────────────

WITH monthly AS (
    SELECT
        strftime('%Y-%m', o.order_purchase_timestamp) AS month,
        ROUND(SUM(oi.price + oi.freight_value), 2)    AS revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY month
)
SELECT
    month,
    revenue,
    LAG(revenue) OVER (ORDER BY month)  AS prev_month_revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY month))
        / LAG(revenue) OVER (ORDER BY month) * 100, 2
    ) AS mom_growth_pct
FROM monthly
ORDER BY month;


-- ── 6. Delivery Performance ───────────────────────────────────────────────────

SELECT
    CASE
        WHEN julianday(o.order_delivered_customer_date)
           - julianday(o.order_purchase_timestamp) <= 7  THEN 'Within 7 days'
        WHEN julianday(o.order_delivered_customer_date)
           - julianday(o.order_purchase_timestamp) <= 14 THEN '8–14 days'
        WHEN julianday(o.order_delivered_customer_date)
           - julianday(o.order_purchase_timestamp) <= 30 THEN '15–30 days'
        ELSE 'Over 30 days'
    END AS delivery_bucket,
    COUNT(*) AS orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_of_total
FROM orders o
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY delivery_bucket
ORDER BY MIN(julianday(o.order_delivered_customer_date)
           - julianday(o.order_purchase_timestamp));


-- ── 7. Average Review Score by Category ──────────────────────────────────────

SELECT
    p.product_category_name AS category,
    ROUND(AVG(r.review_score), 2) AS avg_rating,
    COUNT(r.review_id)            AS review_count
FROM order_reviews r
JOIN orders o      ON r.order_id   = o.order_id
JOIN order_items oi ON o.order_id  = oi.order_id
JOIN products p     ON oi.product_id = p.product_id
GROUP BY category
HAVING review_count >= 20
ORDER BY avg_rating DESC
LIMIT 10;


-- ── 8. Repeat vs One-Time Customers ──────────────────────────────────────────

SELECT
    CASE WHEN order_count = 1 THEN 'One-time'
         ELSE 'Repeat' END   AS customer_type,
    COUNT(*)                  AS customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct
FROM (
    SELECT customer_id, COUNT(order_id) AS order_count
    FROM orders
    WHERE order_status = 'delivered'
    GROUP BY customer_id
) sub
GROUP BY customer_type;
