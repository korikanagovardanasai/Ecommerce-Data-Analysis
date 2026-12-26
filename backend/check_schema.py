import sqlite3
def check_schema():
    conn = sqlite3.connect('../ecommerce_ai.db')
    cursor = conn.cursor()
    tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    print("Tables:", [t[0] for t in tables])
    for t in tables:
        count = cursor.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
        print(f"Table {t[0]} has {count} rows")
        if count == 0:
            schema = cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{t[0]}'").fetchone()[0]
            print(f"Schema for {t[0]}: {schema}")

check_schema()
