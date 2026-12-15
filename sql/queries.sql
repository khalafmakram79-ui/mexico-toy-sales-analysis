-- Analysis queries for the Maven Toys (Mexico) dataset.
-- Each block starts with "-- name:" and is executed by analyse.py.
-- Results are written to outputs/csv/<name>.csv.

-- name: dataset_overview
-- description: Size and span of the dataset.
SELECT
    (SELECT COUNT(*) FROM sales)                       AS sales_lines,
    (SELECT COUNT(DISTINCT date) FROM sales)           AS trading_days,
    (SELECT MIN(date) FROM sales)                      AS first_day,
    (SELECT MAX(date) FROM sales)                      AS last_day,
    (SELECT COUNT(*) FROM stores)                      AS stores,
    (SELECT COUNT(*) FROM products)                    AS products,
    ROUND((SELECT SUM(revenue) FROM sales), 0)         AS revenue,
    ROUND((SELECT SUM(profit) FROM sales), 0)          AS profit;

-- name: monthly_revenue
-- description: Revenue and profit by calendar month.
SELECT
    strftime('%Y', date)  AS year,
    strftime('%m', date)  AS month,
    ROUND(SUM(revenue), 0) AS revenue,
    ROUND(SUM(profit), 0)  AS profit,
    SUM(units)             AS units
FROM sales
GROUP BY year, month
ORDER BY year, month;

-- name: yoy_growth
-- description: Like-for-like growth. 2023 stops on 30 Sep, so only Jan-Sep is compared.
SELECT
    strftime('%Y', date)                      AS year,
    COUNT(DISTINCT date)                      AS trading_days,
    SUM(units)                                AS units,
    ROUND(SUM(revenue), 0)                    AS revenue,
    ROUND(SUM(revenue) / SUM(units), 2)       AS revenue_per_unit,
    ROUND(100.0 * SUM(profit) / SUM(revenue), 1) AS margin_pct
FROM sales
WHERE strftime('%m', date) <= '09'
GROUP BY year
ORDER BY year;

-- name: category_performance
-- description: Revenue and profit by product category.
SELECT
    p.category,
    SUM(s.units)                                              AS units,
    ROUND(SUM(s.revenue), 0)                                  AS revenue,
    ROUND(SUM(s.profit), 0)                                   AS profit,
    ROUND(100.0 * SUM(s.profit) / SUM(s.revenue), 1)          AS margin_pct,
    ROUND(100.0 * SUM(s.revenue) / (SELECT SUM(revenue) FROM sales), 1) AS revenue_share_pct,
    ROUND(100.0 * SUM(s.profit)  / (SELECT SUM(profit)  FROM sales), 1) AS profit_share_pct
FROM sales s
JOIN products p USING (product_id)
GROUP BY p.category
ORDER BY revenue DESC;

-- name: location_type_performance
-- description: Revenue per store and margin by store location type.
SELECT
    st.location_type,
    COUNT(DISTINCT st.store_id)                                  AS stores,
    ROUND(SUM(s.revenue), 0)                                     AS revenue,
    ROUND(SUM(s.revenue) / COUNT(DISTINCT st.store_id), 0)       AS revenue_per_store,
    ROUND(100.0 * SUM(s.profit) / SUM(s.revenue), 1)             AS margin_pct,
    ROUND(100.0 * SUM(s.revenue) / (SELECT SUM(revenue) FROM sales), 1) AS revenue_share_pct
FROM sales s
JOIN stores st USING (store_id)
GROUP BY st.location_type
ORDER BY revenue DESC;

-- name: store_ranking
-- description: Every store by revenue, with its margin and location type.
SELECT
    st.store_id,
    st.store_name,
    st.city,
    st.location_type,
    st.open_date,
    ROUND(SUM(s.revenue), 0)                    AS revenue,
    ROUND(SUM(s.profit), 0)                     AS profit,
    ROUND(100.0 * SUM(s.profit) / SUM(s.revenue), 1) AS margin_pct
FROM sales s
JOIN stores st USING (store_id)
GROUP BY st.store_id, st.store_name, st.city, st.location_type, st.open_date
ORDER BY revenue DESC;

-- name: day_of_week
-- description: Average revenue per trading day, Monday first.
WITH daily AS (
    SELECT date, strftime('%w', date) AS dow, SUM(revenue) AS revenue
    FROM sales
    GROUP BY date
)
SELECT
    CASE dow
        WHEN '0' THEN 'Sun' WHEN '1' THEN 'Mon' WHEN '2' THEN 'Tue' WHEN '3' THEN 'Wed'
        WHEN '4' THEN 'Thu' WHEN '5' THEN 'Fri' WHEN '6' THEN 'Sat'
    END                          AS day,
    COUNT(*)                     AS trading_days,
    ROUND(AVG(revenue), 0)       AS avg_daily_revenue,
    ROUND(SUM(revenue), 0)       AS revenue
FROM daily
GROUP BY dow
ORDER BY (CAST(dow AS INTEGER) + 6) % 7;

-- name: product_pareto
-- description: Products ranked by revenue with their cumulative share.
WITH prod AS (
    SELECT p.product_name, p.category, SUM(s.revenue) AS revenue, SUM(s.units) AS units
    FROM sales s
    JOIN products p USING (product_id)
    GROUP BY p.product_name, p.category
)
SELECT
    product_name,
    category,
    ROUND(revenue, 0)   AS revenue,
    units,
    ROUND(100.0 * revenue / (SELECT SUM(revenue) FROM prod), 1) AS revenue_share_pct,
    ROUND(
        100.0 * SUM(revenue) OVER (ORDER BY revenue DESC ROWS UNBOUNDED PRECEDING)
        / (SELECT SUM(revenue) FROM prod), 1
    ) AS cumulative_share_pct
FROM prod
ORDER BY revenue DESC;

-- name: inventory_health
-- description: The stock snapshot split by days of supply, using the last 90 days of sales as the run rate.
WITH velocity AS (
    SELECT store_id, product_id, SUM(units) / 90.0 AS daily_units
    FROM sales
    WHERE date > date((SELECT MAX(date) FROM sales), '-90 days')
    GROUP BY store_id, product_id
),
snap AS (
    SELECT i.store_id, i.product_id, i.stock_on_hand, p.unit_cost,
           COALESCE(v.daily_units, 0) AS daily_units
    FROM inventory i
    JOIN products p USING (product_id)
    LEFT JOIN velocity v USING (store_id, product_id)
)
SELECT
    CASE
        WHEN stock_on_hand = 0                 THEN '1 Out of stock'
        WHEN daily_units = 0                   THEN '2 No recent sales'
        WHEN stock_on_hand / daily_units < 14  THEN '3 Under 14 days'
        WHEN stock_on_hand / daily_units < 45  THEN '4 14-45 days'
        WHEN stock_on_hand / daily_units < 120 THEN '5 45-120 days'
        ELSE '6 Over 120 days'
    END AS supply_bucket,
    COUNT(*)                                AS store_product_pairs,
    SUM(stock_on_hand)                      AS units_on_hand,
    ROUND(SUM(stock_on_hand * unit_cost), 0) AS value_at_cost
FROM snap
GROUP BY supply_bucket
ORDER BY supply_bucket;

-- name: stockout_pairs
-- description: Store x product pairs with nothing on the shelf but recent sales behind them.
WITH velocity AS (
    SELECT store_id, product_id, SUM(units) / 90.0 AS daily_units
    FROM sales
    WHERE date > date((SELECT MAX(date) FROM sales), '-90 days')
    GROUP BY store_id, product_id
)
SELECT
    st.store_name,
    st.city,
    st.location_type,
    p.product_name,
    p.category,
    ROUND(v.daily_units, 2)                      AS daily_units_last_90d,
    p.unit_price,
    ROUND(v.daily_units * p.unit_price * 7, 0)   AS weekly_revenue_at_risk
FROM inventory i
JOIN products p  USING (product_id)
JOIN stores st   USING (store_id)
JOIN velocity v  USING (store_id, product_id)
WHERE i.stock_on_hand = 0
  AND v.daily_units > 0
ORDER BY weekly_revenue_at_risk DESC;

-- name: stockout_summary
-- description: What the out-of-stock list is worth against a normal week.
WITH velocity AS (
    SELECT store_id, product_id, SUM(units) / 90.0 AS daily_units
    FROM sales
    WHERE date > date((SELECT MAX(date) FROM sales), '-90 days')
    GROUP BY store_id, product_id
),
snap AS (
    SELECT i.stock_on_hand, p.unit_price, COALESCE(v.daily_units, 0) AS daily_units
    FROM inventory i
    JOIN products p USING (product_id)
    LEFT JOIN velocity v USING (store_id, product_id)
)
SELECT
    SUM(CASE WHEN stock_on_hand = 0 THEN 1 ELSE 0 END)                AS out_of_stock_pairs,
    ROUND(SUM(CASE WHEN stock_on_hand = 0 THEN daily_units * unit_price * 7 ELSE 0 END), 0) AS weekly_revenue_at_risk,
    (SELECT ROUND(SUM(revenue) / COUNT(DISTINCT date) * 7, 0) FROM sales) AS avg_weekly_revenue
FROM snap;

-- name: store_age_vs_revenue
-- description: Revenue against how long each store has been open.
SELECT
    st.store_id,
    st.store_name,
    st.location_type,
    st.open_date,
    CAST(strftime('%Y', '2023-09-30') AS INTEGER) - CAST(strftime('%Y', st.open_date) AS INTEGER) AS years_open,
    ROUND(SUM(s.revenue), 0) AS revenue
FROM sales s
JOIN stores st USING (store_id)
GROUP BY st.store_id, st.store_name, st.location_type, st.open_date
ORDER BY revenue DESC;

-- name: product_performance
-- description: All 35 products with units, revenue and margin.
SELECT
    p.product_name,
    p.category,
    ROUND(p.unit_price, 2)                             AS unit_price,
    ROUND(p.unit_cost, 2)                              AS unit_cost,
    SUM(s.units)                                       AS units,
    ROUND(SUM(s.revenue), 0)                           AS revenue,
    ROUND(SUM(s.profit), 0)                            AS profit,
    ROUND(100.0 * SUM(s.profit) / SUM(s.revenue), 1)   AS margin_pct
FROM sales s
JOIN products p USING (product_id)
GROUP BY p.product_name, p.category, p.unit_price, p.unit_cost
ORDER BY revenue DESC;
