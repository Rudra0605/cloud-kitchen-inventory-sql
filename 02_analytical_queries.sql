-- 02_analytical_queries.sql: Core Analytical Views (Joins, CTEs, Window Functions)

-- ---------------------------------------------------------------------------
-- 1. ABC CLASSIFICATION & SLOW MOVERS (Based on Total Consumption Cost Value)
--    Class A: Top <= 80% of cumulative consumption cost value
--    Class B: > 80% to <= 95% of cumulative consumption cost value
--    Class C: > 95% (slow movers / low-value tail)
-- ---------------------------------------------------------------------------
DROP VIEW IF EXISTS v_abc_classification;
CREATE VIEW v_abc_classification AS
WITH sku_demand AS (
    SELECT
        i.ingredient_id,
        i.sku_code,
        i.ingredient_name,
        i.category,
        i.unit_cost_inr,
        i.shelf_life_days,
        i.reorder_point_qty,
        SUM(d.units_consumed_qty) AS total_units_consumed,
        SUM(d.order_count) AS total_orders,
        ROUND(SUM(d.units_consumed_qty * i.unit_cost_inr), 2) AS consumption_cost_inr,
        ROUND(SUM(d.gross_dish_revenue_inr), 2) AS gross_dish_revenue_inr
    FROM ingredients i
    LEFT JOIN daily_order_demand d
        ON i.ingredient_id = d.ingredient_id
    GROUP BY
        i.ingredient_id, i.sku_code, i.ingredient_name, i.category,
        i.unit_cost_inr, i.shelf_life_days, i.reorder_point_qty
),
sku_ranked AS (
    SELECT
        *,
        SUM(consumption_cost_inr) OVER () AS network_total_cost_inr,
        SUM(consumption_cost_inr) OVER (ORDER BY consumption_cost_inr DESC, ingredient_id ASC) AS running_cost_inr,
        RANK() OVER (ORDER BY consumption_cost_inr DESC, ingredient_id ASC) AS value_rank
    FROM sku_demand
)
SELECT
    value_rank,
    sku_code,
    ingredient_name,
    category,
    shelf_life_days,
    reorder_point_qty,
    ROUND(total_units_consumed, 2) AS total_units_consumed,
    total_orders,
    consumption_cost_inr,
    gross_dish_revenue_inr,
    ROUND(
        CASE
            WHEN network_total_cost_inr > 0
            THEN (consumption_cost_inr * 100.0) / network_total_cost_inr
            ELSE 0.0
        END, 2
    ) AS cost_share_pct,
    ROUND(
        CASE
            WHEN network_total_cost_inr > 0
            THEN (running_cost_inr * 100.0) / network_total_cost_inr
            ELSE 0.0
        END, 2
    ) AS cumulative_cost_pct,
    CASE
        WHEN network_total_cost_inr = 0 THEN 'C'
        WHEN ((running_cost_inr - consumption_cost_inr) * 100.0 / network_total_cost_inr) < 80.0 THEN 'A'
        WHEN ((running_cost_inr - consumption_cost_inr) * 100.0 / network_total_cost_inr) < 95.0 THEN 'B'
        ELSE 'C'
    END AS abc_class,
    CASE
        WHEN ((running_cost_inr - consumption_cost_inr) * 100.0 / network_total_cost_inr) >= 95.0
             OR total_units_consumed < (reorder_point_qty * 3.0)
        THEN 'Slow Mover Review'
        ELSE 'Normal / Core'
    END AS movement_flag
FROM sku_ranked;


-- ---------------------------------------------------------------------------
-- 2. STOCK-OUT FREQUENCY & KITCHEN IMPACT (Outlet x Ingredient + Streaks)
-- ---------------------------------------------------------------------------
DROP VIEW IF EXISTS v_stockout_frequency;
CREATE VIEW v_stockout_frequency AS
WITH ordered_logs AS (
    SELECT
        l.outlet_id,
        o.outlet_name,
        o.city_zone,
        o.kitchen_tier,
        l.ingredient_id,
        i.sku_code,
        i.ingredient_name,
        i.category,
        l.log_date,
        l.stockout_flag,
        l.stockout_minutes,
        LAG(l.stockout_flag) OVER (
            PARTITION BY l.outlet_id, l.ingredient_id
            ORDER BY l.log_date
        ) AS prev_day_stockout
    FROM daily_inventory_logs l
    INNER JOIN outlets o
        ON l.outlet_id = o.outlet_id
    INNER JOIN ingredients i
        ON l.ingredient_id = i.ingredient_id
),
stockout_agg AS (
    SELECT
        outlet_id,
        outlet_name,
        city_zone,
        kitchen_tier,
        ingredient_id,
        sku_code,
        ingredient_name,
        category,
        COUNT(*) AS logged_days,
        SUM(stockout_flag) AS stockout_days,
        SUM(stockout_minutes) AS total_stockout_minutes,
        SUM(
            CASE
                WHEN stockout_flag = 1 AND COALESCE(prev_day_stockout, 0) = 1 THEN 1
                ELSE 0
            END
        ) AS repeat_back_to_back_stockout_days
    FROM ordered_logs
    GROUP BY
        outlet_id, outlet_name, city_zone, kitchen_tier,
        ingredient_id, sku_code, ingredient_name, category
)
SELECT
    outlet_id,
    outlet_name,
    city_zone,
    kitchen_tier,
    sku_code,
    ingredient_name,
    category,
    logged_days,
    stockout_days,
    ROUND((stockout_days * 100.0) / NULLIF(logged_days, 0), 2) AS stockout_rate_pct,
    total_stockout_minutes,
    repeat_back_to_back_stockout_days,
    DENSE_RANK() OVER (
        PARTITION BY outlet_id
        ORDER BY stockout_days DESC, total_stockout_minutes DESC
    ) AS outlet_stockout_rank,
    DENSE_RANK() OVER (
        ORDER BY stockout_days DESC, total_stockout_minutes DESC
    ) AS network_stockout_rank
FROM stockout_agg
WHERE stockout_days > 0;


-- ---------------------------------------------------------------------------
-- 3. DEMAND TREND BY CATEGORY (Monthly Rollup, MoM Growth & 7-Day Rolling Avg)
-- ---------------------------------------------------------------------------
DROP VIEW IF EXISTS v_category_demand_trends;
CREATE VIEW v_category_demand_trends AS
WITH daily_cat AS (
    SELECT
        i.category,
        d.order_date,
        STRFTIME('%Y-%m', d.order_date) AS year_month,
        SUM(d.units_consumed_qty) AS daily_units_consumed,
        SUM(d.order_count) AS daily_orders,
        SUM(d.gross_dish_revenue_inr) AS daily_revenue_inr
    FROM daily_order_demand d
    INNER JOIN ingredients i
        ON d.ingredient_id = i.ingredient_id
    GROUP BY i.category, d.order_date, STRFTIME('%Y-%m', d.order_date)
),
daily_with_rolling AS (
    SELECT
        category,
        order_date,
        year_month,
        daily_units_consumed,
        daily_orders,
        daily_revenue_inr,
        AVG(daily_units_consumed) OVER (
            PARTITION BY category
            ORDER BY order_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS rolling_7d_avg_units
    FROM daily_cat
),
monthly_cat AS (
    SELECT
        category,
        year_month,
        ROUND(SUM(daily_units_consumed), 2) AS monthly_units_consumed,
        ROUND(AVG(rolling_7d_avg_units), 2) AS avg_7d_rolling_units,
        SUM(daily_orders) AS monthly_orders,
        ROUND(SUM(daily_revenue_inr), 2) AS monthly_revenue_inr
    FROM daily_with_rolling
    GROUP BY category, year_month
)
SELECT
    category,
    year_month,
    monthly_units_consumed,
    LAG(monthly_units_consumed) OVER (PARTITION BY category ORDER BY year_month) AS prev_month_units,
    ROUND(
        CASE
            WHEN LAG(monthly_units_consumed) OVER (PARTITION BY category ORDER BY year_month) > 0
            THEN (
                (monthly_units_consumed - LAG(monthly_units_consumed) OVER (PARTITION BY category ORDER BY year_month))
                * 100.0
            ) / LAG(monthly_units_consumed) OVER (PARTITION BY category ORDER BY year_month)
            ELSE NULL
        END, 2
    ) AS mom_units_growth_pct,
    avg_7d_rolling_units,
    monthly_orders,
    monthly_revenue_inr,
    ROUND(
        CASE
            WHEN LAG(monthly_revenue_inr) OVER (PARTITION BY category ORDER BY year_month) > 0
            THEN (
                (monthly_revenue_inr - LAG(monthly_revenue_inr) OVER (PARTITION BY category ORDER BY year_month))
                * 100.0
            ) / LAG(monthly_revenue_inr) OVER (PARTITION BY category ORDER BY year_month)
            ELSE NULL
        END, 2
    ) AS mom_revenue_growth_pct
FROM monthly_cat;