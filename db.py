import os

DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()
# valori ammessi: "sqlite" oppure "postgres"


if DB_BACKEND == "postgres":
    from db_postgres import get_db, init_db
else:
    from db_sqlite import get_db, init_db