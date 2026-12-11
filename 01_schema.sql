-- 01_schema.sql: Cloud-Kitchen Network (12 Outlets) Inventory & Demand Schema

DROP TABLE IF EXISTS daily_order_demand;
DROP TABLE IF EXISTS daily_inventory_logs;
DROP TABLE IF EXISTS ingredients;
DROP TABLE IF EXISTS outlets;

CREATE TABLE outlets (
    outlet_id INTEGER PRIMARY KEY,
    outlet_name TEXT NOT NULL UNIQUE,
    city_zone TEXT NOT NULL,
    kitchen_tier TEXT NOT NULL CHECK (kitchen_tier IN ('High-Volume Hub', 'Standard Kitchen', 'Express Pod'))
);

CREATE TABLE ingredients (
    ingredient_id INTEGER PRIMARY KEY,
    sku_code TEXT NOT NULL UNIQUE,
    ingredient_name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_cost_inr REAL NOT NULL CHECK (unit_cost_inr >= 0),
    shelf_life_days INTEGER NOT NULL CHECK (shelf_life_days > 0),
    reorder_point_qty REAL NOT NULL CHECK (reorder_point_qty >= 0)
);

CREATE TABLE daily_inventory_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    outlet_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    log_date TEXT NOT NULL, -- YYYY-MM-DD
    opening_stock_qty REAL NOT NULL CHECK (opening_stock_qty >= 0),
    received_qty REAL NOT NULL CHECK (received_qty >= 0),
    closing_stock_qty REAL NOT NULL CHECK (closing_stock_qty >= 0),
    stockout_flag INTEGER NOT NULL DEFAULT 0 CHECK (stockout_flag IN (0, 1)),
    stockout_minutes INTEGER NOT NULL DEFAULT 0 CHECK (stockout_minutes >= 0),
    FOREIGN KEY (outlet_id) REFERENCES outlets(outlet_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id),
    UNIQUE (outlet_id, ingredient_id, log_date)
);

CREATE TABLE daily_order_demand (
    demand_id INTEGER PRIMARY KEY AUTOINCREMENT,
    outlet_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    order_date TEXT NOT NULL, -- YYYY-MM-DD
    units_consumed_qty REAL NOT NULL CHECK (units_consumed_qty >= 0),
    order_count INTEGER NOT NULL CHECK (order_count >= 0),
    gross_dish_revenue_inr REAL NOT NULL CHECK (gross_dish_revenue_inr >= 0),
    FOREIGN KEY (outlet_id) REFERENCES outlets(outlet_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id),
    UNIQUE (outlet_id, ingredient_id, order_date)
);

CREATE INDEX idx_inv_date_outlet ON daily_inventory_logs(log_date, outlet_id);
CREATE INDEX idx_inv_ingredient ON daily_inventory_logs(ingredient_id);
CREATE INDEX idx_dem_date_outlet ON daily_order_demand(order_date, outlet_id);
CREATE INDEX idx_dem_ingredient ON daily_order_demand(ingredient_id);