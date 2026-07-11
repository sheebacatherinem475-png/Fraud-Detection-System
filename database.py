import sqlite3

conn = sqlite3.connect("fraud.db")

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS predictions(

id INTEGER PRIMARY KEY AUTOINCREMENT,

step REAL,

type TEXT,

amount REAL,

prediction TEXT,

probability REAL,

risk TEXT

)
""")

conn.commit()

conn.close()

print("Database Created Successfully!")