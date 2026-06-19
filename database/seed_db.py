"""
seed_db.py  —  SQLite database banao aur sample data daalo
Run: python seed_db.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "knowledge.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

conn = sqlite3.connect(DB_PATH)

# ── FAQs Table ─────────────────────────────────────────────────────────────────
conn.execute("DROP TABLE IF EXISTS faqs")
conn.execute("""
    CREATE TABLE faqs (
        id       INTEGER PRIMARY KEY,
        question TEXT,
        answer   TEXT
    )
""")
conn.executemany("INSERT INTO faqs VALUES (?,?,?)", [
    (1,  "What are your office hours?",         "Our office is open Monday to Friday, 9 AM to 6 PM."),
    (2,  "Where are you located?",               "We are located in Rawalpindi, Punjab, Pakistan."),
    (3,  "How can I contact support?",           "You can reach support at support@company.com or call 051-1234567."),
    (4,  "What is your return policy?",          "We offer a 30-day return policy on all products."),
    (5,  "Do you offer free shipping?",          "Yes, free shipping on orders above 2000 rupees."),
    (6,  "What payment methods do you accept?",  "We accept cash, bank transfer, JazzCash, and EasyPaisa."),
    (7,  "How long does delivery take?",         "Delivery takes 2 to 3 business days within Pakistan."),
    (8,  "Do you have a warranty?",              "All electronics come with a 1 year manufacturer warranty."),
    (9,  "Can I track my order?",                "Yes, you will receive a tracking number via SMS after dispatch."),
    (10, "Do you ship internationally?",         "Currently we only ship within Pakistan."),
])

# ── Products Table ─────────────────────────────────────────────────────────────
conn.execute("DROP TABLE IF EXISTS products")
conn.execute("""
    CREATE TABLE products (
        id          INTEGER PRIMARY KEY,
        name        TEXT,
        category    TEXT,
        price       INTEGER,
        description TEXT
    )
""")
conn.executemany("INSERT INTO products VALUES (?,?,?,?,?)", [
    (1,  "Laptop Pro 15",       "Electronics", 120000, "Intel Core i7, 16GB RAM, 512GB SSD"),
    (2,  "Wireless Mouse",      "Electronics",   2500, "Ergonomic design, 2.4GHz wireless"),
    (3,  "Mechanical Keyboard", "Electronics",   8500, "RGB backlit, Blue switches"),
    (4,  "USB-C Hub",           "Electronics",   4500, "7-in-1 hub with HDMI and USB ports"),
    (5,  "Monitor 24 inch",     "Electronics",  35000, "Full HD IPS display, 75Hz"),
    (6,  "Webcam HD",           "Electronics",   7500, "1080p with built-in microphone"),
    (7,  "Desk Lamp LED",       "Furniture",     3000, "Adjustable brightness, USB powered"),
    (8,  "Ergonomic Chair",     "Furniture",    35000, "Lumbar support, adjustable height"),
    (9,  "Notebook Pack",       "Stationery",    1200, "Pack of 5 A5 notebooks"),
    (10, "Headphones",          "Electronics",  12000, "Noise cancelling, 30hr battery"),
])

# ── Contacts Table ─────────────────────────────────────────────────────────────
conn.execute("DROP TABLE IF EXISTS contacts")
conn.execute("""
    CREATE TABLE contacts (
        id    INTEGER PRIMARY KEY,
        name  TEXT,
        role  TEXT,
        phone TEXT,
        email TEXT
    )
""")
conn.executemany("INSERT INTO contacts VALUES (?,?,?,?,?)", [
    (1, "Ahmed Khan",    "CEO",             "0300-1234567", "ahmed@company.com"),
    (2, "Sara Ali",      "Sales Manager",   "0301-2345678", "sara@company.com"),
    (3, "Bilal Hussain", "Support Lead",    "0302-3456789", "bilal@company.com"),
    (4, "Ayesha Malik",  "HR Manager",      "0303-4567890", "ayesha@company.com"),
    (5, "Usman Raza",    "Tech Lead",       "0304-5678901", "usman@company.com"),
])

conn.commit()
conn.close()

print(f"Database created: {DB_PATH}")
print("  faqs     : 10 rows")
print("  products : 10 rows")
print("  contacts :  5 rows")
print("\nSample questions to ask:")
print("  'What are your office hours?'")
print("  'Tell me about the laptop'")
print("  'Who is the sales manager?'")
print("  'What is the price of headphones?'")