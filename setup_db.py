"""
setup_db.py - creates the database and seeds it with reviews.

Run it with: python setup_db.py

Note: draft_reply starts empty now - a separate script,
generate_drafts.py, fills those in using the real Claude API.
That keeps "storing reviews" and "generating AI drafts" as two
separate, simpler steps instead of one complicated one.
"""

import sqlite3
import json

connection = sqlite3.connect("review_agent.db")
cursor = connection.cursor()

# Added a new column: escalated (0 = normal, 1 = sensitive review
# that needs extra owner attention). SQLite doesn't have a true
# boolean type, so 0/1 integers are the normal way to represent it.
cursor.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        id TEXT PRIMARY KEY,
        reviewer_name TEXT,
        star_rating INTEGER,
        review_text TEXT,
        draft_reply TEXT,
        status TEXT DEFAULT 'pending',
        escalated INTEGER DEFAULT 0
    )
""")

# A running log of every approve/reject action ever taken - separate
# from the "reviews" table, which only ever holds each review's
# CURRENT status. This is what powers the History page.
cursor.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        review_id TEXT,
        reviewer_name TEXT,
        action TEXT,
        draft_text TEXT,
        timestamp TEXT
    )
""")

with open("fake_reviews.json", "r", encoding="utf-8") as f:
    reviews = json.load(f)

for review in reviews:
    cursor.execute("""
        INSERT OR IGNORE INTO reviews (id, reviewer_name, star_rating, review_text, draft_reply, status, escalated)
        VALUES (?, ?, ?, ?, NULL, 'pending', 0)
    """, (review["id"], review["reviewer_name"], review["star_rating"], review["review_text"]))

connection.commit()
connection.close()

print("Database created and seeded (drafts empty - run generate_drafts.py next)")
