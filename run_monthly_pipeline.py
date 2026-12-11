import argparse
import os
import sqlite3
import pandas as pd

REQUIRED_COLS = [
    "outlet_id",
    "ingredient_id",
    "log_date",
    "opening_stock_qty",
    "received_qty",
    "closing_stock_qty",
    "stockout_flag",
    "stockout_minutes",
    "units_consumed_qty",
    "order_count",
    "gross_dish_revenue_inr",
]


def validate_batch(df: pd.DataFrame, conn: sqlite3.Connection) -> pd.DataFrame:
    missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in CSV: {missing_cols}")

    if df.empty:
        raise ValueError("Input CSV has 0 rows.")

    out = df.copy()
    out["log_date"] = pd.to_datetime(out["log_date"], errors="raise").dt.strftime("%Y-%m-%d")

    valid_outlets = set(pd.read_sql("SELECT outlet_id FROM outlets", conn)["outlet_id"].tolist())
    valid_ingredients = set(pd.read_sql("SELECT ingredient_id FROM ingredients", conn)["ingredient_id"].tolist())

    bad_outlets = set(out["outlet_id"].unique()) - valid_outlets
    bad_ingredients = set(out["ingredient_id"].unique()) - valid_ingredients
    if bad_outlets:
        raise ValueError(f"Unknown outlet_id values found: {sorted(bad_outlets)}")
    if bad_ingredients:
        raise ValueError(f"Unknown ingredient_id values found: {sorted(bad_ingredients)}")

    non_neg_cols = [
        "opening_stock_qty", "received_qty", "closing_stock_qty",
        "stockout_minutes", "units_consumed_qty", "order_count", "gross_dish_revenue_inr"
    ]
    for col in non_neg_cols:
        if (out[col] < 0).any():
            raise ValueError(f"Negative values detected in column '{col}'.")

    if not set(out["stockout_flag"].dropna().unique()).issubset({0, 1}):
        raise ValueError("stockout_flag must contain only 0 or 1.")

    return out


def run_pipeline(csv_path: str, db_path: str = "cloud_kitchen.db", sql_path: str = "02_analytical_queries.sql") -> None:
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Monthly CSV file not found: {csv_path}")

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        raw_batch = pd.read_csv(csv_path)
        clean_batch = validate_batch(raw_batch, conn)

        inv_records = list(
            clean_batch[[
                "outlet_id", "ingredient_id", "log_date",
                "opening_stock_qty", "received_qty", "closing_stock_qty",
                "stockout_flag", "stockout_minutes"
            ]].itertuples(index=False, name=None)
        )

        dem_records = list(
            clean_batch[[
                "outlet_id", "ingredient_id", "log_date",
                "units_consumed_qty", "order_count", "gross_dish_revenue_inr"
            ]].itertuples(index=False, name=None)
        )

        with conn:
            conn.executemany(
                """INSERT OR REPLACE INTO daily_inventory_logs
                   (outlet_id, ingredient_id, log_date, opening_stock_qty, received_qty, closing_stock_qty, stockout_flag, stockout_minutes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?);""",
                inv_records
            )
            conn.executemany(
                """INSERT OR REPLACE INTO daily_order_demand
                   (outlet_id, ingredient_id, order_date, units_consumed_qty, order_count, gross_dish_revenue_inr)
                   VALUES (?, ?, ?, ?, ?, ?);""",
                dem_records
            )
            with open(sql_path, "r", encoding="utf-8") as f:
                conn.executescript(f.read())

        os.makedirs("outputs", exist_ok=True)
        abc_df = pd.read_sql("SELECT * FROM v_abc_classification", conn)
        so_df = pd.read_sql("SELECT * FROM v_stockout_frequency ORDER BY stockout_days DESC, total_stockout_minutes DESC", conn)
        cat_df = pd.read_sql("SELECT * FROM v_category_demand_trends ORDER BY category, year_month", conn)

        abc_df.to_csv("outputs/abc_classification.csv", index=False)
        so_df.to_csv("outputs/stockout_frequency.csv", index=False)
        cat_df.to_csv("outputs/category_demand_trends.csv", index=False)

        total_inv_rows = pd.read_sql("SELECT COUNT(*) AS cnt FROM daily_inventory_logs", conn)["cnt"].iloc[0]
        total_dem_rows = pd.read_sql("SELECT COUNT(*) AS cnt FROM daily_order_demand", conn)["cnt"].iloc[0]
        months_loaded = pd.read_sql("SELECT DISTINCT STRFTIME('%Y-%m', order_date) AS ym FROM daily_order_demand ORDER BY ym", conn)["ym"].tolist()

        print("=== ONE-STEP PIPELINE COMPLETE ===")
        print(f"Loaded batch       : {csv_path} ({len(clean_batch):,} rows)")
        print(f"Months in DB       : {', '.join(months_loaded)}")
        print(f"Total DB rows      : {total_inv_rows:,} inventory | {total_dem_rows:,} demand")
        print("Exported snapshots : outputs/abc_classification.csv, outputs/stockout_frequency.csv, outputs/category_demand_trends.csv")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="One-step cloud-kitchen monthly data ingestion & SQL view refresh.")
    parser.add_argument("--csv", required=True, help="Path to next month's CSV file (e.g., data/month_2026_12_sample.csv)")
    parser.add_argument("--db", default="cloud_kitchen.db", help="Path to SQLite database")
    parser.add_argument("--sql", default="02_analytical_queries.sql", help="Path to analytical SQL script")
    args = parser.parse_args()
    run_pipeline(args.csv, args.db, args.sql)
