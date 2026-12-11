import sqlite3
import pandas as pd

conn = sqlite3.connect("cloud_kitchen.db")
with open("02_analytical_queries.sql", "r", encoding="utf-8") as f:
    conn.executescript(f.read())

abc = pd.read_sql(
    "SELECT value_rank, sku_code, ingredient_name, abc_class, movement_flag, cost_share_pct, cumulative_cost_pct FROM v_abc_classification",
    conn
)
print("=== ABC TOP 6 ===")
print(abc.head(6).to_string(index=False))
print("\n=== ABC BOTTOM 6 ===")
print(abc.tail(6).to_string(index=False))

print("\n=== TOP STOCK-OUTS ===")
so = pd.read_sql(
    """SELECT outlet_name, sku_code, ingredient_name, stockout_days, stockout_rate_pct,
              total_stockout_minutes, repeat_back_to_back_stockout_days
       FROM v_stockout_frequency
       ORDER BY stockout_days DESC, total_stockout_minutes DESC
       LIMIT 8""",
    conn
)
print(so.to_string(index=False))

print("\n=== CATEGORY DEMAND TRENDS ===")
cat = pd.read_sql(
    """SELECT category, year_month, monthly_units_consumed, mom_units_growth_pct,
              monthly_revenue_inr, mom_revenue_growth_pct
       FROM v_category_demand_trends
       ORDER BY category, year_month""",
    conn
)
print(cat.to_string(index=False))
conn.close()
