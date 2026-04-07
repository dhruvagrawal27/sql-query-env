"""
Database setup and task definitions for the SQL Query Environment.

A realistic multi-table e-commerce analytics database with:
- 8 interconnected tables
- 150+ rows of realistic seed data
- 9 tasks across 4 difficulty levels (easy, medium, hard, expert)
- Grading with partial credit, order-sensitivity, and type coercion
"""

import sqlite3
import math
from typing import List, Dict, Any, Tuple, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    segment TEXT NOT NULL DEFAULT 'Regular',
    signup_date TEXT NOT NULL,
    referral_source TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT NOT NULL,
    price REAL NOT NULL,
    cost REAL NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'completed',
    shipping_fee REAL NOT NULL DEFAULT 0.0,
    discount_pct REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    review_text TEXT,
    created_at TEXT NOT NULL,
    helpful_votes INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS support_tickets (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    order_id INTEGER,
    category TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL,
    resolved_at TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (order_id) REFERENCES orders(id)
);

CREATE TABLE IF NOT EXISTS marketing_campaigns (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    channel TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    budget REAL NOT NULL,
    target_segment TEXT
);

CREATE TABLE IF NOT EXISTS campaign_conversions (
    id INTEGER PRIMARY KEY,
    campaign_id INTEGER NOT NULL,
    customer_id INTEGER NOT NULL,
    order_id INTEGER NOT NULL,
    conversion_date TEXT NOT NULL,
    FOREIGN KEY (campaign_id) REFERENCES marketing_campaigns(id),
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (order_id) REFERENCES orders(id)
);
"""

SEED_CUSTOMERS = [
    (1,"Aarav Sharma","aarav@email.com","Mumbai","India","VIP","2023-06-15","organic"),
    (2,"Priya Patel","priya@email.com","Delhi","India","Premium","2023-08-20","referral"),
    (3,"Rahul Gupta","rahul@email.com","Bangalore","India","Regular","2024-01-10","paid_ad"),
    (4,"Sneha Reddy","sneha@email.com","Hyderabad","India","Premium","2024-02-05","social_media"),
    (5,"Amit Kumar","amit@email.com","Chennai","India","Regular","2024-04-18","organic"),
    (6,"John Smith","john@email.com","New York","USA","VIP","2023-03-01","organic"),
    (7,"Emily Chen","emily@email.com","San Francisco","USA","Premium","2023-05-15","referral"),
    (8,"Michael Brown","michael@email.com","London","UK","Regular","2023-09-20","paid_ad"),
    (9,"Sofia Garcia","sofia@email.com","Madrid","Spain","Regular","2024-03-12","social_media"),
    (10,"Yuki Tanaka","yuki@email.com","Tokyo","Japan","VIP","2023-01-30","organic"),
    (11,"Neha Joshi","neha@email.com","Pune","India","Regular","2024-05-22","referral"),
    (12,"David Wilson","david@email.com","Sydney","Australia","Premium","2024-06-14","paid_ad"),
    (13,"Ananya Iyer","ananya@email.com","Mumbai","India","Regular","2024-07-01","organic"),
    (14,"Carlos Ruiz","carlos@email.com","Mexico City","Mexico","Regular","2024-01-25","social_media"),
    (15,"Lisa Wang","lisa@email.com","Shanghai","China","Premium","2023-11-08","referral"),
    (16,"Ravi Verma","ravi@email.com","Delhi","India","VIP","2023-04-10","organic"),
    (17,"Emma Taylor","emma@email.com","Toronto","Canada","Regular","2024-02-28","paid_ad"),
    (18,"Hans Mueller","hans@email.com","Berlin","Germany","Premium","2023-07-19","organic"),
    (19,"Fatima Al-Hassan","fatima@email.com","Dubai","UAE","VIP","2023-02-14","referral"),
    (20,"Vikram Singh","vikram@email.com","Bangalore","India","Premium","2024-08-05","social_media"),
]

SEED_PRODUCTS = [
    (1,"Wireless Earbuds Pro","Electronics","Audio",79.99,32.00,150,1),
    (2,"Organic Green Tea 100g","Food & Beverage","Tea",12.50,4.00,500,1),
    (3,"Running Shoes X1","Sports","Footwear",129.99,52.00,80,1),
    (4,"Python Programming Book","Books","Technical",45.00,12.00,200,1),
    (5,"Yoga Mat Premium","Sports","Accessories",35.00,10.00,120,1),
    (6,"Bluetooth Speaker","Electronics","Audio",59.99,24.00,90,1),
    (7,"Coffee Maker Deluxe","Home & Kitchen","Appliances",89.99,35.00,60,1),
    (8,"Vitamin C Supplement","Health","Supplements",18.99,5.00,300,1),
    (9,"Laptop Stand Adjustable","Electronics","Accessories",49.99,18.00,110,1),
    (10,"Novel - The Last Garden","Books","Fiction",15.99,4.50,250,1),
    (11,"Protein Powder 1kg","Health","Supplements",42.00,15.00,180,1),
    (12,"Smart Watch Basic","Electronics","Wearables",199.99,80.00,45,1),
    (13,"Mechanical Keyboard","Electronics","Accessories",109.99,42.00,70,1),
    (14,"Resistance Bands Set","Sports","Accessories",24.99,6.00,200,1),
    (15,"Espresso Beans 500g","Food & Beverage","Coffee",22.00,8.00,150,1),
    (16,"LED Desk Lamp","Home & Kitchen","Lighting",39.99,14.00,95,1),
    (17,"Data Science Handbook","Books","Technical",55.00,16.00,100,1),
    (18,"Wireless Mouse","Electronics","Accessories",29.99,10.00,220,1),
    (19,"Hiking Backpack 40L","Sports","Bags",79.99,28.00,65,1),
    (20,"Multivitamin Gummies","Health","Supplements",14.99,4.00,400,1),
    (21,"Discontinued Headphones","Electronics","Audio",149.99,60.00,0,0),
]

SEED_ORDERS = [
    (1,1,"2024-01-05","completed",5.99,0),(2,1,"2024-03-15","completed",0,10),
    (3,2,"2024-02-01","completed",5.99,0),(4,3,"2024-02-20","completed",5.99,5),
    (5,4,"2024-03-10","completed",0,0),(6,5,"2024-05-25","completed",5.99,0),
    (7,6,"2024-01-08","completed",0,15),(8,6,"2024-02-14","completed",5.99,0),
    (9,7,"2024-01-20","completed",0,10),(10,7,"2024-04-22","completed",5.99,0),
    (11,8,"2024-02-05","completed",8.99,0),(12,9,"2024-04-20","completed",8.99,0),
    (13,10,"2024-01-12","completed",0,20),(14,10,"2024-03-30","completed",0,0),
    (15,2,"2024-05-10","cancelled",5.99,0),(16,3,"2024-06-05","completed",0,5),
    (17,11,"2024-06-01","completed",5.99,0),(18,1,"2024-07-20","completed",0,10),
    (19,4,"2024-07-15","completed",5.99,0),(20,12,"2024-07-01","completed",8.99,0),
    (21,13,"2024-07-25","completed",5.99,0),(22,14,"2024-02-15","completed",8.99,0),
    (23,15,"2024-01-18","completed",0,10),(24,16,"2024-01-22","completed",0,15),
    (25,16,"2024-04-15","completed",0,0),(26,17,"2024-03-20","completed",8.99,5),
    (27,18,"2024-02-10","completed",8.99,0),(28,19,"2024-01-05","completed",0,20),
    (29,19,"2024-05-18","completed",0,0),(30,20,"2024-08-10","completed",5.99,0),
    (31,1,"2024-09-01","refunded",0,0),(32,5,"2024-08-20","completed",5.99,10),
    (33,6,"2024-06-10","completed",0,0),(34,10,"2024-07-05","completed",0,5),
    (35,8,"2024-05-15","cancelled",8.99,0),(36,15,"2024-06-22","completed",0,0),
    (37,2,"2024-08-01","completed",5.99,0),(38,4,"2024-09-10","completed",5.99,0),
    (39,3,"2024-09-15","completed",0,10),(40,11,"2024-09-20","completed",5.99,0),
]

SEED_ORDER_ITEMS = [
    (1,1,1,1,79.99),(2,1,2,3,12.50),(3,2,12,1,199.99),(4,2,4,1,45.00),
    (5,3,3,1,129.99),(6,3,5,2,35.00),(7,4,4,2,45.00),(8,4,9,1,49.99),
    (9,5,6,1,59.99),(10,5,7,1,89.99),(11,5,16,1,39.99),(12,6,1,2,79.99),
    (13,6,11,1,42.00),(14,7,12,1,199.99),(15,7,13,1,109.99),(16,8,3,1,129.99),
    (17,8,8,2,18.99),(18,9,1,1,79.99),(19,9,10,3,15.99),(20,10,6,2,59.99),
    (21,10,18,1,29.99),(22,11,7,1,89.99),(23,11,4,1,45.00),(24,12,5,1,35.00),
    (25,12,2,5,12.50),(26,13,12,1,199.99),(27,13,9,2,49.99),(28,13,17,1,55.00),
    (29,14,10,1,15.99),(30,14,11,2,42.00),(31,15,8,3,18.99),(32,16,1,1,79.99),
    (33,16,6,1,59.99),(34,17,3,1,129.99),(35,17,5,1,35.00),(36,17,14,2,24.99),
    (37,18,17,1,55.00),(38,18,11,1,42.00),(39,19,12,1,199.99),(40,19,2,2,12.50),
    (41,20,7,1,89.99),(42,20,1,1,79.99),(43,21,18,2,29.99),(44,21,10,1,15.99),
    (45,22,19,1,79.99),(46,22,14,1,24.99),(47,23,12,1,199.99),(48,23,15,2,22.00),
    (49,24,13,1,109.99),(50,24,1,2,79.99),(51,25,17,1,55.00),(52,25,4,1,45.00),
    (53,26,3,1,129.99),(54,26,5,1,35.00),(55,27,9,1,49.99),(56,27,16,1,39.99),
    (57,28,12,1,199.99),(58,28,7,1,89.99),(59,29,15,3,22.00),(60,29,2,4,12.50),
    (61,30,3,1,129.99),(62,30,14,2,24.99),(63,31,13,1,109.99),(64,32,6,1,59.99),
    (65,32,8,2,18.99),(66,33,17,1,55.00),(67,33,9,1,49.99),(68,34,15,2,22.00),
    (69,34,19,1,79.99),(70,35,6,1,59.99),(71,36,17,1,55.00),(72,36,4,2,45.00),
    (73,37,1,1,79.99),(74,37,20,3,14.99),(75,38,13,1,109.99),(76,38,18,1,29.99),
    (77,39,12,1,199.99),(78,39,11,1,42.00),(79,40,7,1,89.99),(80,40,2,2,12.50),
]

SEED_REVIEWS = [
    (1,1,1,5,"Amazing sound quality, best purchase!","2024-01-15",12),
    (2,1,12,4,"Good features for the price, battery ok","2024-03-20",8),
    (3,2,3,5,"Very comfortable for daily running","2024-02-10",15),
    (4,2,5,4,"Nice mat, good grip on all surfaces","2024-02-05",6),
    (5,3,4,5,"Excellent Python resource, well written","2024-02-25",20),
    (6,4,6,3,"Decent speaker but bass is weak","2024-03-15",4),
    (7,4,7,4,"Makes great coffee every morning","2024-03-20",9),
    (8,6,12,5,"Love this smart watch, very responsive!","2024-01-10",18),
    (9,7,1,4,"Good earbuds, battery could be better","2024-01-25",7),
    (10,7,10,3,"Okay read, predictable plot","2024-01-22",3),
    (11,8,7,5,"Best coffee maker I have ever owned","2024-02-15",14),
    (12,10,12,4,"Nice design, tracks steps accurately","2024-01-18",11),
    (13,10,9,5,"Perfect laptop stand, very sturdy","2024-01-16",16),
    (14,3,1,4,"Solid earbuds for the price point","2024-06-10",5),
    (15,11,3,5,"Great for daily runs and marathons","2024-06-08",10),
    (16,5,1,4,"Good value, comfortable fit","2024-05-30",6),
    (17,12,7,4,"Reliable, brews fast every time","2024-07-05",7),
    (18,1,4,5,"Must read for every Python developer","2024-07-25",22),
    (19,4,12,5,"Exceeded all my expectations","2024-07-20",13),
    (20,9,5,4,"Good quality, non-slip surface","2024-04-25",5),
    (21,6,13,4,"Great typing feel, a bit loud","2024-01-12",9),
    (22,14,19,5,"Perfect hiking backpack, very durable","2024-02-20",11),
    (23,15,12,3,"Good but overpriced for features","2024-01-22",4),
    (24,16,13,5,"Best keyboard I have ever used","2024-01-28",17),
    (25,18,9,4,"Solid build quality, adjustable","2024-02-15",8),
    (26,19,12,5,"Fantastic watch, love the display","2024-01-08",19),
    (27,17,3,4,"Comfortable but runs a bit small","2024-03-25",6),
    (28,13,18,3,"Works fine, nothing remarkable","2024-07-28",2),
    (29,20,3,5,"Best running shoes I have owned","2024-08-15",8),
    (30,3,12,4,"Good value smart watch","2024-09-18",5),
]

SEED_SUPPORT_TICKETS = [
    (1,1,1,"shipping","low","resolved","2024-01-08","2024-01-09"),
    (2,2,3,"product_quality","medium","resolved","2024-02-05","2024-02-08"),
    (3,8,11,"shipping","high","resolved","2024-02-07","2024-02-10"),
    (4,3,4,"billing","medium","resolved","2024-02-22","2024-02-23"),
    (5,6,7,"returns","low","closed","2024-01-10","2024-01-15"),
    (6,4,5,"product_quality","high","resolved","2024-03-12","2024-03-15"),
    (7,9,12,"shipping","medium","resolved","2024-04-22","2024-04-25"),
    (8,5,6,"billing","low","resolved","2024-05-28","2024-05-29"),
    (9,11,17,"product_quality","critical","resolved","2024-06-03","2024-06-08"),
    (10,7,10,"returns","medium","resolved","2024-04-24","2024-04-28"),
    (11,1,18,"shipping","low","resolved","2024-07-22","2024-07-23"),
    (12,12,20,"billing","medium","resolved","2024-07-03","2024-07-05"),
    (13,14,22,"shipping","high","resolved","2024-02-18","2024-02-22"),
    (14,16,24,"product_quality","medium","resolved","2024-01-25","2024-01-28"),
    (15,6,33,"other","low","closed","2024-06-12","2024-06-13"),
    (16,3,39,"billing","medium","open","2024-09-16",None),
    (17,10,34,"returns","high","in_progress","2024-07-08",None),
    (18,4,38,"product_quality","critical","open","2024-09-12",None),
    (19,20,30,"shipping","medium","resolved","2024-08-12","2024-08-14"),
    (20,15,36,"billing","low","resolved","2024-06-24","2024-06-25"),
]

SEED_CAMPAIGNS = [
    (1,"New Year Sale","email","2024-01-01","2024-01-15",5000.00,None),
    (2,"Spring Electronics","search_ads","2024-03-01","2024-03-31",8000.00,"Premium"),
    (3,"Summer Fitness","social_media","2024-06-01","2024-06-30",6000.00,None),
    (4,"VIP Exclusive","email","2024-01-01","2024-12-31",3000.00,"VIP"),
    (5,"Back to School","display_ads","2024-08-01","2024-09-15",4500.00,None),
    (6,"Holiday Special","search_ads","2024-07-01","2024-07-31",7000.00,None),
]

SEED_CONVERSIONS = [
    (1,1,1,1,"2024-01-05"),(2,1,6,7,"2024-01-08"),(3,1,10,13,"2024-01-12"),
    (4,4,10,13,"2024-01-12"),(5,1,15,23,"2024-01-18"),(6,4,19,28,"2024-01-05"),
    (7,2,2,2,"2024-03-15"),(8,2,4,5,"2024-03-10"),(9,3,11,17,"2024-06-01"),
    (10,3,5,32,"2024-08-20"),(11,6,1,18,"2024-07-20"),(12,6,4,19,"2024-07-15"),
    (13,6,12,20,"2024-07-01"),(14,5,3,39,"2024-09-15"),(15,5,20,30,"2024-08-10"),
]


def create_database():
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)
    conn.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?,?,?)", SEED_CUSTOMERS)
    conn.executemany("INSERT INTO products VALUES (?,?,?,?,?,?,?,?)", SEED_PRODUCTS)
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", SEED_ORDERS)
    conn.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", SEED_ORDER_ITEMS)
    conn.executemany("INSERT INTO reviews VALUES (?,?,?,?,?,?,?)", SEED_REVIEWS)
    conn.executemany("INSERT INTO support_tickets VALUES (?,?,?,?,?,?,?,?)", SEED_SUPPORT_TICKETS)
    conn.executemany("INSERT INTO marketing_campaigns VALUES (?,?,?,?,?,?,?)", SEED_CAMPAIGNS)
    conn.executemany("INSERT INTO campaign_conversions VALUES (?,?,?,?,?)", SEED_CONVERSIONS)
    conn.commit()
    return conn


SCHEMA_DESCRIPTION = """Database Schema (SQLite):

CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL, country TEXT NOT NULL,
    segment TEXT NOT NULL,       -- 'Regular', 'Premium', 'VIP'
    signup_date TEXT NOT NULL,   -- 'YYYY-MM-DD'
    referral_source TEXT         -- 'organic', 'paid_ad', 'referral', 'social_media'
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL, category TEXT NOT NULL, subcategory TEXT NOT NULL,
    price REAL NOT NULL,
    cost REAL NOT NULL,          -- unit cost for profit margin calculation
    stock_quantity INTEGER NOT NULL,
    is_active INTEGER NOT NULL   -- 1=active, 0=discontinued
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL,    -- 'YYYY-MM-DD'
    status TEXT NOT NULL,        -- 'completed', 'cancelled', 'refunded', 'pending'
    shipping_fee REAL NOT NULL,
    discount_pct REAL NOT NULL   -- percentage discount 0-100
);

CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL, unit_price REAL NOT NULL
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    review_text TEXT, created_at TEXT NOT NULL,
    helpful_votes INTEGER NOT NULL
);

CREATE TABLE support_tickets (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_id INTEGER REFERENCES orders(id),
    category TEXT NOT NULL,      -- 'shipping', 'product_quality', 'billing', 'returns', 'other'
    priority TEXT NOT NULL,      -- 'low', 'medium', 'high', 'critical'
    status TEXT NOT NULL,        -- 'open', 'in_progress', 'resolved', 'closed'
    created_at TEXT NOT NULL,
    resolved_at TEXT             -- NULL if unresolved
);

CREATE TABLE marketing_campaigns (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL, channel TEXT NOT NULL,
    start_date TEXT NOT NULL, end_date TEXT NOT NULL,
    budget REAL NOT NULL,
    target_segment TEXT          -- matches customers.segment, NULL = all segments
);

CREATE TABLE campaign_conversions (
    id INTEGER PRIMARY KEY,
    campaign_id INTEGER NOT NULL REFERENCES marketing_campaigns(id),
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_id INTEGER NOT NULL REFERENCES orders(id),
    conversion_date TEXT NOT NULL
);"""


class Task:
    def __init__(self, task_id, description, difficulty, expected_query, grading_notes, order_sensitive=False):
        self.task_id = task_id
        self.description = description
        self.difficulty = difficulty
        self.expected_query = expected_query
        self.grading_notes = grading_notes
        self.order_sensitive = order_sensitive
        self._expected_result = None
        self._expected_columns = None

    def compute_expected(self, conn):
        cursor = conn.execute(self.expected_query)
        self._expected_columns = [desc[0] for desc in cursor.description]
        self._expected_result = cursor.fetchall()

    def grade(self, conn, query):
        if self._expected_result is None:
            self.compute_expected(conn)
        try:
            cursor = conn.execute(query)
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
        except Exception as e:
            return 0.001, f"SQL Error: {str(e)}"

        expected_cols = self._expected_columns
        expected_rows = self._expected_result
        score = 0.0
        hints = []

        if len(columns) == len(expected_cols):
            score += 0.10
        else:
            hints.append(f"Expected {len(expected_cols)} columns, got {len(columns)}.")

        norm_exp = [c.lower().replace(" ", "_") for c in expected_cols]
        norm_act = [c.lower().replace(" ", "_") for c in columns]
        if norm_act == norm_exp:
            score += 0.10
        elif set(norm_act) == set(norm_exp):
            score += 0.05
            hints.append("Column names match but order is wrong.")
        else:
            matching = len(set(norm_act) & set(norm_exp))
            if matching > 0:
                score += 0.02
            hints.append(f"Expected columns: {', '.join(expected_cols)}")

        if len(rows) == len(expected_rows):
            score += 0.15
        else:
            if abs(len(rows) - len(expected_rows)) <= 2 and len(expected_rows) > 0:
                score += 0.05
            hints.append(f"Expected {len(expected_rows)} rows, got {len(rows)}.")

        def normalize_row(row):
            result = []
            for val in row:
                if isinstance(val, float):
                    result.append(round(val, 2))
                elif isinstance(val, str):
                    result.append(val.strip().lower())
                elif val is None:
                    result.append(None)
                else:
                    result.append(val)
            return tuple(result)

        if self.order_sensitive:
            norm_expected = [normalize_row(r) for r in expected_rows]
            norm_actual = [normalize_row(r) for r in rows]
            if norm_actual == norm_expected:
                score += 0.55
            else:
                matches = sum(1 for a, e in zip(norm_actual, norm_expected) if a == e)
                max_len = max(len(norm_expected), 1)
                score += 0.55 * (matches / max_len)
                if matches < max_len:
                    hints.append(f"{max_len - matches} rows differ or are in wrong position.")
        else:
            norm_expected = set(normalize_row(r) for r in expected_rows)
            norm_actual = set(normalize_row(r) for r in rows)
            if norm_actual == norm_expected:
                score += 0.55
            else:
                intersection = len(norm_actual & norm_expected)
                union = len(norm_actual | norm_expected)
                if union > 0:
                    jaccard = intersection / union
                    score += 0.55 * jaccard
                    missing = len(norm_expected - norm_actual)
                    extra = len(norm_actual - norm_expected)
                    if missing > 0:
                        hints.append(f"{missing} expected rows missing.")
                    if extra > 0:
                        hints.append(f"{extra} unexpected rows in result.")

        if score >= 0.8:
            score += 0.10
        elif score >= 0.5:
            score += 0.05

        hint_str = " | ".join(hints) if hints else "Looking good!"
        # Clamp to (0, 1) exclusive — validator requires strictly between 0 and 1
        final_score = round(min(score, 1.0), 4)
        final_score = max(0.001, min(0.999, final_score))
        return final_score, hint_str


TASKS = {
    "easy_1": Task("easy_1",
        "List all VIP customers with their name, country, and signup_date. Order by signup_date ascending.",
        "easy",
        "SELECT name, country, signup_date FROM customers WHERE segment = 'VIP' ORDER BY signup_date ASC",
        "Simple WHERE + ORDER BY.", order_sensitive=True),

    "easy_2": Task("easy_2",
        "Find all active products in the 'Electronics' category. Return the product name, subcategory, and price. Order by price descending.",
        "easy",
        "SELECT name, subcategory, price FROM products WHERE category = 'Electronics' AND is_active = 1 ORDER BY price DESC",
        "Filter on two columns.", order_sensitive=True),

    "medium_1": Task("medium_1",
        "Find the top 5 products by total revenue from completed orders only. Revenue = SUM(quantity * unit_price). Return product_name, category, and total_revenue (rounded to 2 decimals). Order by total_revenue descending.",
        "medium",
        """SELECT p.name AS product_name, p.category, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue
           FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id
           WHERE o.status = 'completed' GROUP BY p.id, p.name, p.category ORDER BY total_revenue DESC LIMIT 5""",
        "JOIN + GROUP BY + aggregate + LIMIT.", order_sensitive=True),

    "medium_2": Task("medium_2",
        "For each customer segment ('Regular', 'Premium', 'VIP'), calculate: num_customers (distinct customers with completed orders), total_orders (count of completed orders), and avg_order_value (average of per-order totals where order_total = SUM(quantity * unit_price) per order, rounded to 2 decimals). Order by avg_order_value descending.",
        "medium",
        """SELECT c.segment,
                  COUNT(DISTINCT c.id) AS num_customers,
                  COUNT(DISTINCT o.id) AS total_orders,
                  ROUND(AVG(order_total), 2) AS avg_order_value
           FROM customers c
           JOIN orders o ON c.id = o.customer_id
           JOIN (SELECT order_id, SUM(quantity * unit_price) AS order_total FROM order_items GROUP BY order_id) oi_totals ON o.id = oi_totals.order_id
           WHERE o.status = 'completed'
           GROUP BY c.segment ORDER BY avg_order_value DESC""",
        "Subquery for order totals + GROUP BY segment.", order_sensitive=True),

    "medium_3": Task("medium_3",
        "Find all products that have an average review rating below 4.5 and at least 2 reviews. Return product_name, category, avg_rating (rounded to 2 decimals), and review_count. Order by avg_rating ascending.",
        "medium",
        """SELECT p.name AS product_name, p.category, ROUND(AVG(r.rating), 2) AS avg_rating, COUNT(r.id) AS review_count
           FROM products p JOIN reviews r ON p.id = r.product_id
           GROUP BY p.id, p.name, p.category HAVING AVG(r.rating) < 4.5 AND COUNT(r.id) >= 2 ORDER BY avg_rating ASC""",
        "GROUP BY + HAVING with two conditions.", order_sensitive=True),

    "hard_1": Task("hard_1",
        "Calculate the profit margin for each product category from completed orders. Profit per item = (unit_price - product cost) * quantity. Return category, total_revenue (SUM of quantity * unit_price, rounded to 2), total_profit (SUM of (unit_price - cost) * quantity, rounded to 2), and profit_margin_pct (total_profit / total_revenue * 100, rounded to 1 decimal). Only include categories with total_revenue > 200. Order by profit_margin_pct descending.",
        "hard",
        """SELECT p.category,
                  ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue,
                  ROUND(SUM((oi.unit_price - p.cost) * oi.quantity), 2) AS total_profit,
                  ROUND(SUM((oi.unit_price - p.cost) * oi.quantity) * 100.0 / SUM(oi.quantity * oi.unit_price), 1) AS profit_margin_pct
           FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id
           WHERE o.status = 'completed' GROUP BY p.category HAVING SUM(oi.quantity * oi.unit_price) > 200
           ORDER BY profit_margin_pct DESC""",
        "Complex calculated field using cost, HAVING, percentage.", order_sensitive=True),

    "hard_2": Task("hard_2",
        "Find customers who have had at least one support ticket with priority 'high' or 'critical' AND who have also left at least one review with rating <= 3. Return customer_name, total_tickets (count of high/critical tickets), low_rating_reviews (count of reviews with rating <= 3), and total_spent (sum of quantity * unit_price from completed orders, rounded to 2). Order by total_spent descending.",
        "hard",
        """SELECT c.name AS customer_name, ticket_counts.total_tickets, review_counts.low_rating_reviews, ROUND(spend.total_spent, 2) AS total_spent
           FROM customers c
           JOIN (SELECT customer_id, COUNT(*) AS total_tickets FROM support_tickets WHERE priority IN ('high','critical') GROUP BY customer_id) ticket_counts ON c.id = ticket_counts.customer_id
           JOIN (SELECT customer_id, COUNT(*) AS low_rating_reviews FROM reviews WHERE rating <= 3 GROUP BY customer_id) review_counts ON c.id = review_counts.customer_id
           JOIN (SELECT o.customer_id, SUM(oi.quantity * oi.unit_price) AS total_spent FROM orders o JOIN order_items oi ON o.id = oi.order_id WHERE o.status = 'completed' GROUP BY o.customer_id) spend ON c.id = spend.customer_id
           ORDER BY total_spent DESC""",
        "Multiple correlated subqueries joined together.", order_sensitive=True),

    "expert_1": Task("expert_1",
        "Calculate the month-over-month revenue growth for completed orders in 2024. For each month (as month_str in format 'YYYY-MM'), compute: monthly_revenue (SUM of quantity * unit_price, rounded to 2), prev_month_revenue (previous month's revenue, NULL for first month, rounded to 2), and growth_pct (percentage change from previous month, rounded to 1 decimal, NULL for first month). growth_pct = (monthly_revenue - prev_month_revenue) / prev_month_revenue * 100. Order by month_str ascending. Hint: use window functions LAG() or a self-join on month values.",
        "expert",
        """WITH monthly AS (
             SELECT strftime('%Y-%m', o.order_date) AS month_str, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS monthly_revenue
             FROM orders o JOIN order_items oi ON o.id = oi.order_id
             WHERE o.status = 'completed' AND o.order_date >= '2024-01-01' AND o.order_date < '2025-01-01'
             GROUP BY strftime('%Y-%m', o.order_date)
           )
           SELECT month_str, monthly_revenue,
                  LAG(monthly_revenue) OVER (ORDER BY month_str) AS prev_month_revenue,
                  ROUND((monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY month_str)) * 100.0 / LAG(monthly_revenue) OVER (ORDER BY month_str), 1) AS growth_pct
           FROM monthly ORDER BY month_str ASC""",
        "CTE + window function LAG() + percentage calculation.", order_sensitive=True),

    "expert_2": Task("expert_2",
        "Calculate the ROI for each marketing campaign. campaign_revenue = total revenue from orders linked through campaign_conversions (SUM of quantity * unit_price from order_items for completed orders only). ROI = (campaign_revenue - budget) / budget * 100. Return campaign_name, channel, budget, campaign_revenue (rounded to 2), num_conversions (count of conversions for completed orders), and roi_pct (rounded to 1 decimal). Only include campaigns with at least 1 conversion. Order by roi_pct descending.",
        "expert",
        """WITH conversion_revenue AS (
             SELECT cc.campaign_id, cc.order_id, SUM(oi.quantity * oi.unit_price) AS order_revenue
             FROM campaign_conversions cc JOIN orders o ON cc.order_id = o.id JOIN order_items oi ON o.id = oi.order_id
             WHERE o.status = 'completed' GROUP BY cc.campaign_id, cc.order_id
           )
           SELECT mc.name AS campaign_name, mc.channel, mc.budget,
                  ROUND(SUM(cr.order_revenue), 2) AS campaign_revenue,
                  COUNT(DISTINCT cr.order_id) AS num_conversions,
                  ROUND((SUM(cr.order_revenue) - mc.budget) * 100.0 / mc.budget, 1) AS roi_pct
           FROM marketing_campaigns mc JOIN conversion_revenue cr ON mc.id = cr.campaign_id
           GROUP BY mc.id, mc.name, mc.channel, mc.budget ORDER BY roi_pct DESC""",
        "CTE + multi-table JOIN through junction table + ROI calculation.", order_sensitive=True),
}


def get_task(task_id):
    if task_id not in TASKS:
        raise ValueError(f"Unknown task: {task_id}. Available: {sorted(TASKS.keys())}")
    return TASKS[task_id]
