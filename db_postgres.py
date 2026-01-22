import os
import psycopg
from psycopg.rows import dict_row
from werkzeug.security import generate_password_hash


DATABASE_URL = os.environ.get("DATABASE_URL")  # es: postgresql://user:pass@localhost:5432/ecommerce


def get_db():
    if not DATABASE_URL:
        raise RuntimeError("Missing DATABASE_URL environment variable for PostgreSQL.")
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    return conn


def init_db():
    # Crea tabelle se non esistono (idempotente)
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        email TEXT NOT NULL UNIQUE,
        full_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Admin demo (upsert)
    admin_email = "admin@shop.local"
    admin_name = "Admin"
    admin_password_hash = generate_password_hash("admin123")

    cur.execute("""
    INSERT INTO users (email, full_name, password_hash)
    VALUES (%s, %s, %s)
    ON CONFLICT (email) DO NOTHING;
    """, (admin_email, admin_name, admin_password_hash))

    cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id SERIAL PRIMARY KEY,
        sku TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        image_url TEXT NOT NULL,
        price NUMERIC(12,2) NOT NULL CHECK (price > 0),
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        product_id INTEGER PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
        qty_on_hand INTEGER NOT NULL CHECK (qty_on_hand >= 0),
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS carts (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS cart_items (
        cart_id INTEGER NOT NULL REFERENCES carts(id) ON DELETE CASCADE,
        product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
        qty INTEGER NOT NULL CHECK (qty > 0),
        PRIMARY KEY (cart_id, product_id)
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        status TEXT NOT NULL CHECK (status IN ('CREATED','PAID','SHIPPED','CANCELLED')),
        total NUMERIC(12,2) NOT NULL CHECK (total >= 0),
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        id SERIAL PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
        product_id INTEGER NOT NULL REFERENCES products(id),
        qty INTEGER NOT NULL CHECK (qty > 0)
    );
    """)

    # Demo products (solo se la tabella è vuota)
    cur.execute("SELECT COUNT(*) AS cnt FROM products;")
    cnt = cur.fetchone()["cnt"]
    if cnt == 0:
        demo_products = [
            ("SKU-TAZZA-001", "Tazza premium", "Tazza in ceramica resistente, ideale per caffè e tè.", "Casa",
             "https://picsum.photos/seed/tazza/600/400", 9.99),
            ("SKU-MAGLIA-001", "Maglietta basic", "Maglietta in cotone, vestibilità comoda.", "Abbigliamento",
             "https://picsum.photos/seed/maglia/600/400", 19.99),
            ("SKU-LIBRO-001", "Libro: Python pratico", "Guida pratica per imparare Python con esempi.", "Libri",
             "https://picsum.photos/seed/libro/600/400", 14.50),
        ]
        for sku, name, desc, cat, img, price in demo_products:
            cur.execute(
                "INSERT INTO products (sku, name, description, category, image_url, price) VALUES (%s, %s, %s, %s, %s, %s)",
                (sku, name, desc, cat, img, price)
            )

        # stock demo per tutti
        cur.execute("SELECT id FROM products;")
        ids = cur.fetchall()
        for r in ids:
            cur.execute("INSERT INTO inventory (product_id, qty_on_hand) VALUES (%s, %s)", (r["id"], 10))

    conn.commit()
    conn.close()