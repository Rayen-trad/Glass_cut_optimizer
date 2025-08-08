# utils/database.py
import sqlite3
import os

DB_NAME = "glass.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    if not os.path.exists(DB_NAME):
        conn = get_connection()
        with open("schema.sql", "r") as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()
        print(f"✅ Database {DB_NAME} created.")
    else:
        print(f"📁 Using existing database {DB_NAME}.")