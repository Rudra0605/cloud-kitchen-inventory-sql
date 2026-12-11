# Cloud-Kitchen SQL & Inventory Analytics Pipeline

An end-to-end relational SQL database, analytical view suite, and automated monthly ETL pipeline built to optimize ingredient spend, detect kitchen stock-out bottlenecks, and track category demand across a **12-outlet cloud-kitchen network (30 F&B SKUs across 5 categories)**.

---

## Business Objectives & Analytical Deliverables

1. **ABC Inventory Classification & Slow-Mover Detection (`v_abc_classification`)**
   * **SQL Techniques:** Joins, Common Table Expressions (CTEs), `SUM() OVER()`, cumulative `SUM() OVER (ORDER BY ... DESC)`, and `RANK()`.
   * **Operational Value:** Segments all 30 SKUs into **Class A** (top ~80% cumulative consumption cost), **Class B** (~15%), and **Class C** (~5%), flagging low-turnover SKUs under `Slow Mover Review` to prevent perishable spoilage and reduce tied-up working capital.

2. **Stock-Out Frequency & Consecutive Streak Analysis (`v_stockout_frequency`)**
   * **SQL Techniques:** Multi-table joins, `LAG() OVER (PARTITION BY outlet_id, ingredient_id ORDER BY log_date)`, conditional aggregation, and `DENSE_RANK()`.
   * **Operational Value:** Measures outlet-level stock-out days, stock-out rate (%), lost prep/service minutes, and **consecutive back-to-back stock-out days**—distinguishing one-off demand spikes from under-calibrated reorder points (`reorder_point_qty`).

3. **Category Demand Trends & Rolling Averages (`v_category_demand_trends`)**
   * **SQL Techniques:** Daily and monthly aggregations, 7-day rolling window (`AVG(...) OVER (PARTITION BY category ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`), and `LAG()` for Month-over-Month (MoM) growth.
   * **Operational Value:** Smooths weekday-to-weekend order volatility using a 7-day rolling average and tracks MoM unit and gross revenue growth across F&B categories.

4. **One-Step Automated Monthly ETL Pipeline (`run_monthly_pipeline.py`)**
   * **Engineering Value:** Ingests new monthly CSV batches via CLI (`--csv`), validates schema headers, foreign keys, and non-negative numeric constraints, performs idempotent upserts into SQLite (`cloud_kitchen.db`), rebuilds all SQL views, and exports fresh CSV snapshots to `outputs/`.

---

## Relational Database Schema (`01_schema.sql`)

| Table | Type | Key Columns & Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `outlets` | Dimension | `outlet_id` (PK), `outlet_code` (UNIQUE), `outlet_name`, `city_zone`, `kitchen_tier` | Stores metadata for 12 cloud-kitchen outlets across 5 zones |
| `ingredients` | Dimension | `ingredient_id` (PK), `sku_code` (UNIQUE), `ingredient_name`, `category`, `unit_cost_inr`, `reorder_point_qty` | Master catalog of 30 F&B SKUs across 5 categories |
| `daily_inventory_logs` | Fact | `log_id` (PK), `(outlet_id, ingredient_id, log_date)` (UNIQUE), `opening_stock_qty`, `received_qty`, `closing_stock_qty`, `stockout_flag`, `stockout_minutes` | Tracks daily stock movement, replenishment, and stock-out downtime |
| `daily_order_demand` | Fact | `demand_id` (PK), `(outlet_id, ingredient_id, order_date)` (UNIQUE), `units_consumed_qty`, `order_count`, `gross_dish_revenue_inr` | Records daily ingredient consumption, order volume, and revenue (INR) |

---

## Tech Stack

* **Database & SQL:** SQLite, Relational Modeling (`FOREIGN KEY`, `CHECK`, `UNIQUE`, Composite Indexes), CTEs, Window Functions (`SUM() OVER`, `AVG() OVER`, `LAG`, `RANK`, `DENSE_RANK`), SQL Views
* **Python & Data Processing:** Python 3, `sqlite3`, `pandas`, `numpy`, `argparse`

---

## Project Structure

```text
task2-cloud-kitchen-sql/
├── 01_schema.sql                  # Normalized 4-table relational DDL, constraints & indexes
├── 01_seed_cloud_kitchen_data.py  # Initializes SQLite DB, seeds baseline months & sample batch
├── 02_analytical_queries.sql      # Analytical SQL views (ABC, stock-outs & category trends)
├── run_queries.py                 # Executes SQL views and prints formatted console summaries
├── run_monthly_pipeline.py        # One-step CLI pipeline for monthly CSV ingestion & export
├── data/
│   └── month_2026_12_sample.csv   # Sample monthly batch input (11,160 daily records)
├── outputs/
│   ├── abc_classification.csv     # Exported SKU ABC segmentation & consumption cost share
│   ├── stockout_frequency.csv     # Exported outlet-SKU stock-out metrics & streak rankings
│   └── category_demand_trends.csv # Exported 7-day rolling & MoM category demand trends
└── README.md
