#!/usr/bin/env python3
"""
Export MiniShop tables to CSV for analysis.

It supports:
- SQLite (store.db file)
- PostgreSQL (DATABASE_URL)

How it decides:
- It reads DB_BACKEND env var:
    DB_BACKEND=sqlite  -> uses SQLITE_PATH (default store.db)
    DB_BACKEND=postgres -> uses DATABASE_URL

Usage examples:

SQLite:
  export DB_BACKEND=sqlite
  export SQLITE_PATH=store.db
  python export_db.py

PostgreSQL:
  export DB_BACKEND=postgres
  export DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME"
  python export_db.py

Output:
  ./exports/YYYYMMDD_HHMMSS/<table>.csv
"""

import os
import csv
import datetime
from pathlib import Path

TABLES = [
    "users",
    "products",
    "inventory",
    "carts",
    "cart_items",
    "orders",
    "order_items",
]

def _ts_folder() -> Path:
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("exports") / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir

def export_sqlite(out_dir: Path) -> None:
    import sqlite3
    db_path = os.environ.get("SQLITE_PATH", "store.db")

    if not Path(db_path).exists():
        raise FileNotFoundError(f"SQLite DB not found: {db_path}")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    for table in TABLES:
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        csv_path = out_dir / f"{table}.csv"

        if not rows:
            cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            with csv_path.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if cols:
                    w.writerow(cols)
            continue

        cols = rows[0].keys()
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(cols))
            w.writeheader()
            for r in rows:
                w.writerow(dict(r))

    conn.close()

def export_postgres(out_dir: Path) -> None:
    import psycopg
    from psycopg.rows import dict_row

    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise RuntimeError("Missing DATABASE_URL for PostgreSQL export.")

    conn = psycopg.connect(dsn, row_factory=dict_row)
    cur = conn.cursor()

    for table in TABLES:
        cur.execute(f"SELECT * FROM {table}")
        rows = cur.fetchall()
        csv_path = out_dir / f"{table}.csv"

        if not rows:
            cur.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table,))
            cols = [r["column_name"] for r in cur.fetchall()]
            with csv_path.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if cols:
                    w.writerow(cols)
            continue

        cols = list(rows[0].keys())
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow(r)

    cur.close()
    conn.close()

def main():
    backend = os.environ.get("DB_BACKEND", "sqlite").lower()
    out_dir = _ts_folder()

    print(f"[export_db] backend={backend}")
    print(f"[export_db] output_dir={out_dir}")

    if backend == "postgres":
        export_postgres(out_dir)
    else:
        export_sqlite(out_dir)

    print("[export_db] Done. CSV files written.")

if __name__ == "__main__":
    main()
