# add_shape_column.py
import sqlite3

DB_NAME = "glass.db"

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE stock ADD COLUMN shape TEXT DEFAULT NULL;")
    print("✅ Column 'shape' added successfully!")
except sqlite3.OperationalError as e:
    if "duplicate column name" in str(e):
        print("🟢 Column 'shape' already exists. No action needed.")
    else:
        print(f"❌ Error: {e}")
finally:
    conn.commit()
    conn.close()