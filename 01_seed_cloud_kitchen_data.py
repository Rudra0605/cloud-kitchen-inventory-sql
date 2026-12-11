import os
import sqlite3
import numpy as np
import pandas as pd

np.random.seed(108)
os.makedirs("data", exist_ok=True)

conn = sqlite3.connect("cloud_kitchen.db")
conn.execute("PRAGMA foreign_keys = ON;")

with open("01_schema.sql", "r", encoding="utf-8") as f:
    conn.executescript(f.read())

# 1. 12 Cloud-Kitchen Outlets
outlets_data = [
    (1, "CK-01 Alkapuri Hub", "West Zone", "High-Volume Hub"),
    (2, "CK-02 Gotri Kitchen", "West Zone", "Standard Kitchen"),
    (3, "CK-03 Akota Pod", "West Zone", "Express Pod"),
    (4, "CK-04 Manjalpur Kitchen", "South Zone", "Standard Kitchen"),
    (5, "CK-05 Makarpura Hub", "South Zone", "High-Volume Hub"),
    (6, "CK-06 Tarsali Pod", "South Zone", "Express Pod"),
    (7, "CK-07 Karelibaug Kitchen", "North Zone", "Standard Kitchen"),
    (8, "CK-08 Nizampura Pod", "North Zone", "Express Pod"),
    (9, "CK-09 Waghodia Hub", "East Zone", "High-Volume Hub"),
    (10, "CK-10 Harni Kitchen", "East Zone", "Standard Kitchen"),
    (11, "CK-11 Sama Express", "North Zone", "Express Pod"),
    (12, "CK-12 Sayajigunj Central", "Central Zone", "High-Volume Hub"),
]
conn.executemany(
    "INSERT INTO outlets (outlet_id, outlet_name, city_zone, kitchen_tier) VALUES (?, ?, ?, ?);",
    outlets_data
)

# 2. 30 Ingredients across 5 F&B Categories (includes fast A-movers & slow C-movers)
ingredients_data = [
    # Proteins & Dairy
    (1, "SKU-PRD-01", "Paneer Block (kg)", "Proteins & Dairy", 360.0, 5, 25.0),
    (2, "SKU-PRD-02", "Boneless Chicken (kg)", "Proteins & Dairy", 280.0, 3, 30.0),
    (3, "SKU-PRD-03", "Mozzarella Cheese (kg)", "Proteins & Dairy", 520.0, 14, 18.0),
    (4, "SKU-PRD-04", "Fresh Cream & Curd (kg)", "Proteins & Dairy", 160.0, 4, 22.0),
    (5, "SKU-PRD-05", "Tofu Specialty (kg)", "Proteins & Dairy", 410.0, 7, 6.0),       # Slow mover
    (6, "SKU-PRD-06", "Mascarpone Tub (kg)", "Proteins & Dairy", 780.0, 10, 4.0),      # Slow mover

    # Produce & Herbs
    (7, "SKU-PRH-01", "Tomatoes & Onions (kg)", "Produce & Herbs", 45.0, 5, 45.0),
    (8, "SKU-PRH-02", "Capsicum & Jalapenos (kg)", "Produce & Herbs", 85.0, 5, 20.0),
    (9, "SKU-PRH-03", "Fresh Coriander & Mint (kg)", "Produce & Herbs", 70.0, 2, 12.0),
    (10, "SKU-PRH-04", "Exotic Lettuce & Basil (kg)", "Produce & Herbs", 220.0, 3, 5.0), # Slow mover
    (11, "SKU-PRH-05", "Baby Spinach Microgreens (kg)", "Produce & Herbs", 260.0, 2, 4.0),# Slow mover
    (12, "SKU-PRH-06", "Garlic & Ginger Paste (kg)", "Produce & Herbs", 120.0, 10, 15.0),

    # Dry Goods & Spices
    (13, "SKU-DGS-01", "Basmati Rice & Flour (kg)", "Dry Goods & Spices", 95.0, 90, 50.0),
    (14, "SKU-DGS-02", "Refined Cooking Oil (L)", "Dry Goods & Spices", 135.0, 120, 40.0),
    (15, "SKU-DGS-03", "Signature Masala Blend (kg)", "Dry Goods & Spices", 310.0, 150, 14.0),
    (16, "SKU-DGS-04", "Tortilla & Pizza Bases (pack)", "Dry Goods & Spices", 65.0, 7, 35.0),
    (17, "SKU-DGS-05", "Saffron & Truffle Salt (g/unit)", "Dry Goods & Spices", 650.0, 180, 3.0), # Slow mover
    (18, "SKU-DGS-06", "Gluten-Free Buckwheat (kg)", "Dry Goods & Spices", 240.0, 90, 5.0),  # Slow mover

    # Packaging & Disposables
    (19, "SKU-PKG-01", "Kraft Meal Bowls (100/pk)", "Packaging & Disposables", 240.0, 365, 25.0),
    (20, "SKU-PKG-02", "Leakproof Curry Containers (100/pk)", "Packaging & Disposables", 290.0, 365, 25.0),
    (21, "SKU-PKG-03", "Cutlery & Napkin Kits (250/pk)", "Packaging & Disposables", 150.0, 365, 20.0),
    (22, "SKU-PKG-04", "Tamper-Evident Delivery Bags (100/pk)", "Packaging & Disposables", 180.0, 365, 22.0),
    (23, "SKU-PKG-05", "Party Platter Boxes (25/pk)", "Packaging & Disposables", 320.0, 365, 4.0),  # Slow mover
    (24, "SKU-PKG-06", "Wooden Skewers (500/pk)", "Packaging & Disposables", 110.0, 365, 5.0),     # Slow mover

    # Beverages & Sauces
    (25, "SKU-BEV-01", "Iced Tea & Cold Brew Base (L)", "Beverages & Sauces", 140.0, 14, 20.0),
    (26, "SKU-BEV-02", "House Peri-Peri & Mayo Dip (L)", "Beverages & Sauces", 155.0, 21, 18.0),
    (27, "SKU-BEV-03", "Carbonated Mixer Cans (24/case)", "Beverages & Sauces", 480.0, 60, 12.0),
    (28, "SKU-BEV-04", "Classic Ketchup & Chili Sachets (500/pk)", "Beverages & Sauces", 190.0, 90, 18.0),
    (29, "SKU-BEV-05", "Matcha Latte Concentrate (L)", "Beverages & Sauces", 690.0, 30, 3.0), # Slow mover
    (30, "SKU-BEV-06", "Artisanal Kombucha Bottles (12/case)", "Beverages & Sauces", 540.0, 45, 4.0),# Slow mover
]
conn.executemany(
    """INSERT INTO ingredients
       (ingredient_id, sku_code, ingredient_name, category, unit_cost_inr, shelf_life_days, reorder_point_qty)
       VALUES (?, ?, ?, ?, ?, ?, ?);""",
    ingredients_data
)

ing_df = pd.DataFrame(
    ingredients_data,
    columns=["ingredient_id", "sku_code", "ingredient_name", "category", "unit_cost_inr", "shelf_life_days", "reorder_point_qty"]
)

tier_mult = {"High-Volume Hub": 1.45, "Standard Kitchen": 1.00, "Express Pod": 0.72}
cat_trend_mult = {
    "Proteins & Dairy": 1.05,
    "Produce & Herbs": 1.02,
    "Dry Goods & Spices": 0.98,
    "Packaging & Disposables": 1.08,
    "Beverages & Sauces": 0.94,
}

# Generate 91 days (2026-09-01 to 2026-11-30) for main DB + Dec 2026 sample batch
dates_main = pd.date_range("2026-09-01", "2026-11-30", freq="D")

def generate_period_records(date_list, start_id_offset=0):
    inv_rows = []
    dem_rows = []
    # Track current stock per (outlet_id, ingredient_id)
    stock_state = {}
    for o_id, _, _, o_tier in outlets_data:
        for _, ing in ing_df.iterrows():
            is_slow = "Slow mover" in str(ing["ingredient_name"]) or ing["reorder_point_qty"] <= 6
            base_open = ing["reorder_point_qty"] * (0.8 if is_slow else 1.5) * tier_mult[o_tier]
            stock_state[(o_id, int(ing["ingredient_id"]))] = round(float(base_open), 2)

    for d_idx, dt in enumerate(date_list):
        d_str = dt.strftime("%Y-%m-%d")
        weekend_boost = 1.22 if dt.dayofweek in (4, 5, 6) else 1.0
        time_drift = 1.0 + (d_idx / max(1, len(date_list))) * 0.08

        for o_id, _, _, o_tier in outlets_data:
            t_mult = tier_mult[o_tier]
            for _, ing in ing_df.iterrows():
                i_id = int(ing["ingredient_id"])
                cat = ing["category"]
                rop = float(ing["reorder_point_qty"])
                is_slow = rop <= 6.0

                opening = stock_state[(o_id, i_id)]

                # Replenish when stock falls below reorder point (with occasional delayed delivery)
                if opening <= rop * t_mult:
                    delivery_delay = (np.random.rand() < 0.08)
                    received = 0.0 if delivery_delay else round(float(rop * t_mult * np.random.uniform(1.6, 2.4)), 2)
                else:
                    received = round(float(rop * t_mult * 0.5), 2) if np.random.rand() < 0.12 else 0.0

                available = opening + received

                # Demand / consumption
                if is_slow:
                    daily_need = max(0.0, np.random.poisson(lam=max(0.2, rop * 0.18 * t_mult)))
                else:
                    mean_need = (rop * 0.42) * t_mult * weekend_boost * time_drift * cat_trend_mult[cat]
                    daily_need = max(1.0, round(float(np.random.normal(loc=mean_need, scale=max(1.0, mean_need * 0.18))), 2))

                if available >= daily_need:
                    consumed = round(float(daily_need), 2)
                    closing = round(float(available - consumed), 2)
                    stockout_flag = 0
                    stockout_mins = 0
                else:
                    # Stock-out occurred during the day
                    consumed = round(float(available), 2)
                    closing = 0.0
                    stockout_flag = 1
                    shortfall_ratio = min(1.0, (daily_need - available) / max(1.0, daily_need))
                    stockout_mins = int(max(25, min(360, shortfall_ratio * 240 + np.random.randint(15, 60))))

                orders_cnt = max(1 if consumed > 0 else 0, int(round(consumed / max(1.0, (rop * 0.12)))))
                dish_rev = round(float(consumed * ing["unit_cost_inr"] * np.random.uniform(2.4, 3.8)), 2)

                stock_state[(o_id, i_id)] = closing

                inv_rows.append((
                    o_id, i_id, d_str, opening, received, closing, stockout_flag, stockout_mins
                ))
                dem_rows.append((
                    o_id, i_id, d_str, consumed, orders_cnt, dish_rev
                ))
    return inv_rows, dem_rows

inv_main, dem_main = generate_period_records(dates_main)

conn.executemany(
    """INSERT INTO daily_inventory_logs
       (outlet_id, ingredient_id, log_date, opening_stock_qty, received_qty, closing_stock_qty, stockout_flag, stockout_minutes)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?);""",
    inv_main
)
conn.executemany(
    """INSERT INTO daily_order_demand
       (outlet_id, ingredient_id, order_date, units_consumed_qty, order_count, gross_dish_revenue_inr)
       VALUES (?, ?, ?, ?, ?, ?);""",
    dem_main
)
conn.commit()

# Create a sample next-month (Dec 2026) CSV batch for Step 3 one-step pipeline testing
dec_dates = pd.date_range("2026-12-01", "2026-12-31", freq="D")
inv_dec, dem_dec = generate_period_records(dec_dates)
dec_df = pd.DataFrame(
    inv_dec,
    columns=["outlet_id", "ingredient_id", "log_date", "opening_stock_qty", "received_qty", "closing_stock_qty", "stockout_flag", "stockout_minutes"]
).merge(
    pd.DataFrame(
        dem_dec,
        columns=["outlet_id", "ingredient_id", "order_date", "units_consumed_qty", "order_count", "gross_dish_revenue_inr"]
    ),
    left_on=["outlet_id", "ingredient_id", "log_date"],
    right_on=["outlet_id", "ingredient_id", "order_date"]
).drop(columns=["order_date"])

dec_csv_path = "data/month_2026_12_sample.csv"
dec_df.to_csv(dec_csv_path, index=False)

print(f"Database initialized: cloud_kitchen.db")
print(f"Outlets: {len(outlets_data)} | Ingredients: {len(ingredients_data)}")
print(f"Inventory logs (Sep-Nov 2026): {len(inv_main):,} rows")
print(f"Order demand logs (Sep-Nov 2026): {len(dem_main):,} rows")
print(f"Sample next-month batch saved to '{dec_csv_path}' ({len(dec_df):,} rows)")
conn.close()