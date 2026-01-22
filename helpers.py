from flask import session
from db import get_db


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db()
    user = conn.execute("SELECT id, email, full_name FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user


def is_admin(user) -> bool:
    return user is not None and user["email"] == "admin@shop.local"


# ---------- CART HELPERS (DB) ----------

def get_or_create_cart_id(user_id: int) -> int:
    conn = get_db()
    cart = conn.execute("SELECT id FROM carts WHERE user_id = ?", (user_id,)).fetchone()
    if cart:
        conn.close()
        return cart["id"]

    conn.execute("INSERT INTO carts (user_id) VALUES (?)", (user_id,))
    conn.commit()
    cart_id = conn.execute("SELECT id FROM carts WHERE user_id = ?", (user_id,)).fetchone()["id"]
    conn.close()
    return cart_id


def get_cart_count_db(user_id: int) -> int:
    cart_id = get_or_create_cart_id(user_id)
    conn = get_db()
    row = conn.execute("SELECT COALESCE(SUM(qty), 0) AS cnt FROM cart_items WHERE cart_id = ?", (cart_id,)).fetchone()
    conn.close()
    return int(row["cnt"])


def add_to_cart_db(user_id: int, product_id: int, qty_add: int = 1) -> bool:
    cart_id = get_or_create_cart_id(user_id)
    conn = get_db()

    inv = conn.execute("SELECT qty_on_hand FROM inventory WHERE product_id = ?", (product_id,)).fetchone()
    stock = inv["qty_on_hand"] if inv else 0

    existing = conn.execute(
        "SELECT qty FROM cart_items WHERE cart_id = ? AND product_id = ?",
        (cart_id, product_id)
    ).fetchone()
    current_qty = existing["qty"] if existing else 0

    if current_qty + qty_add > stock:
        conn.close()
        return False

    if existing:
        conn.execute(
            "UPDATE cart_items SET qty = qty + ? WHERE cart_id = ? AND product_id = ?",
            (qty_add, cart_id, product_id)
        )
    else:
        conn.execute(
            "INSERT INTO cart_items (cart_id, product_id, qty) VALUES (?, ?, ?)",
            (cart_id, product_id, qty_add)
        )

    conn.commit()
    conn.close()
    return True


def remove_one_db(user_id: int, product_id: int) -> None:
    cart_id = get_or_create_cart_id(user_id)
    conn = get_db()

    existing = conn.execute(
        "SELECT qty FROM cart_items WHERE cart_id = ? AND product_id = ?",
        (cart_id, product_id)
    ).fetchone()

    if not existing:
        conn.close()
        return

    if existing["qty"] > 1:
        conn.execute(
            "UPDATE cart_items SET qty = qty - 1 WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id)
        )
    else:
        conn.execute(
            "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id)
        )

    conn.commit()
    conn.close()


def fetch_cart_items_db(user_id: int):
    cart_id = get_or_create_cart_id(user_id)
    conn = get_db()
    rows = conn.execute("""
        SELECT p.id, p.name, p.price, ci.qty
        FROM cart_items ci
        JOIN products p ON p.id = ci.product_id
        WHERE ci.cart_id = ?
    """, (cart_id,)).fetchall()
    conn.close()

    items = []
    total = 0.0
    for r in rows:
        line_total = r["price"] * r["qty"]
        total += line_total
        items.append({
            "id": r["id"],
            "name": r["name"],
            "price": r["price"],
            "qty": r["qty"],
            "line_total": line_total
        })
    return items, total


def clear_cart_db(user_id: int) -> None:
    cart_id = get_or_create_cart_id(user_id)
    conn = get_db()
    conn.execute("DELETE FROM cart_items WHERE cart_id = ?", (cart_id,))
    conn.commit()
    conn.close()