import os
import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = os.environ.get("SQLITE_PATH", "store.db")


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    # Se il file esiste già, non lo tocchiamo
    if os.path.exists(DB_NAME):
        return

    conn = get_db()
    cur = conn.cursor()

    # USERS
    cur.execute("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE,
        full_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # admin demo
    admin_email = "admin@shop.local"
    admin_name = "Admin"
    admin_password_hash = generate_password_hash("admin123")
    cur.execute(
        "INSERT INTO users (email, full_name, password_hash) VALUES (?, ?, ?)",
        (admin_email, admin_name, admin_password_hash)
    )

    # PRODUCTS (versione “seria”)
    cur.execute("""
    CREATE TABLE products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        image_url TEXT NOT NULL,
        price REAL NOT NULL CHECK (price > 0),
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # INVENTORY
    cur.execute("""
    CREATE TABLE inventory (
        product_id INTEGER PRIMARY KEY,
        qty_on_hand INTEGER NOT NULL CHECK (qty_on_hand >= 0),
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)

    # CARTS
    cur.execute("""
    CREATE TABLE carts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)

    cur.execute("""
    CREATE TABLE cart_items (
        cart_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL CHECK (qty > 0),
        PRIMARY KEY (cart_id, product_id),
        FOREIGN KEY(cart_id) REFERENCES carts(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)

    # ORDERS (con status)
    cur.execute("""
    CREATE TABLE orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('CREATED','PAID','SHIPPED','CANCELLED')),
        total REAL NOT NULL CHECK (total >= 0),
                
        -- Stripe fields (per pagamenti seri)
        stripe_session_id TEXT,
        payment_intent_id TEXT,
        paid_at TIMESTAMP,
        
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)

    cur.execute("""
    CREATE TABLE order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)

    # demo products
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
            "INSERT INTO products (sku, name, description, category, image_url, price) VALUES (?, ?, ?, ?, ?, ?)",
            (sku, name, desc, cat, img, price)
        )

    rows = cur.execute("SELECT id FROM products").fetchall()
    for r in rows:
        cur.execute("INSERT INTO inventory (product_id, qty_on_hand) VALUES (?, ?)", (r["id"], 10))

    conn.commit()
    conn.close()