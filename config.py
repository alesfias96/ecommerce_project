import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-unsafe-secret")
    DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()
    SQLITE_PATH = os.environ.get("SQLITE_PATH", "store.db")

    # Quando userai postgres:
    DATABASE_URL = os.environ.get("DATABASE_URL")

    # Cookie secure solo se HTTPS
    COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"

    # Flask debug (solo locale)
    FLASK_DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"