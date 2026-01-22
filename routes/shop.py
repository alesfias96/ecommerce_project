from flask import Blueprint, render_template, request, redirect, url_for, session
from db import get_db
from helpers import (
    current_user,
    add_to_cart_db,
    remove_one_db,
    fetch_cart_items_db,
    get_or_create_cart_id
)
from payments import create_checkout_session
import os

shop_bp = Blueprint("shop", __name__)


@shop_bp.route("/")
def home():
    conn = get_db()
    products = conn.execute("SELECT * FROM products WHERE is_active = 1").fetchall()
    conn.close()
    return render_template("home.html", products=products)


@shop_bp.route("/product/<int:product_id>")
def product_page(product_id):
    conn = get_db()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ? AND is_active = 1",
        (product_id,)
    ).fetchone()
    conn.close()

    if not product:
        return "Prodotto non trovato", 404

    return render_template("product.html", product=product)


@shop_bp.route("/add_to_cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    user = current_user()

    if user:
        ok = add_to_cart_db(user["id"], product_id, 1)
        if not ok:
            return "Stock insufficiente per aggiungere al carrello.", 400
        return redirect(request.referrer or url_for("shop.home"))

    # guest cart in session
    cart = session.get("cart", {})
    pid = str(product_id)
    cart[pid] = cart.get(pid, 0) + 1
    session["cart"] = cart
    return redirect(request.referrer or url_for("shop.home"))


@shop_bp.route("/cart")
def cart():
    user = current_user()

    if user:
        items, total = fetch_cart_items_db(user["id"])
        return render_template("cart.html", items=items, total=total)

    cart = session.get("cart", {})
    if not cart:
        return render_template("cart.html", items=[], total=0)

    conn = get_db()
    items = []
    total = 0

    for pid_str, qty in cart.items():
        product = conn.execute("SELECT * FROM products WHERE id = ?", (pid_str,)).fetchone()
        if product:
            line_total = product["price"] * qty
            total += line_total
            items.append({
                "id": product["id"],
                "name": product["name"],
                "price": product["price"],
                "qty": qty,
                "line_total": line_total
            })

    conn.close()
    return render_template("cart.html", items=items, total=total)


@shop_bp.route("/remove_one/<int:product_id>", methods=["POST"])
def remove_one(product_id):
    user = current_user()

    if user:
        remove_one_db(user["id"], product_id)
        return redirect(url_for("shop.cart"))

    cart = session.get("cart", {})
    pid = str(product_id)
    if pid in cart:
        cart[pid] -= 1
        if cart[pid] <= 0:
            del cart[pid]
    session["cart"] = cart
    return redirect(url_for("shop.cart"))


@shop_bp.route("/checkout", methods=["POST"])
def checkout():
    user = current_user()
    if not user:
        return redirect(url_for("auth.login"))

    items, total = fetch_cart_items_db(user["id"])
    if not items:
        return redirect(url_for("shop.home"))

    conn = get_db()
    cur = conn.cursor()

    try:
        # lock transazione (SQLite)
        cur.execute("BEGIN IMMEDIATE;")

        # controlla stock
        for it in items:
            inv = cur.execute(
                "SELECT qty_on_hand FROM inventory WHERE product_id = ?",
                (it["id"],)
            ).fetchone()
            stock = inv["qty_on_hand"] if inv else 0
            if it["qty"] > stock:
                raise Exception(f"Stock insufficiente per prodotto {it['name']}")

        # crea ordine CREATED
        cur.execute(
            "INSERT INTO orders (user_id, status, total) VALUES (?, 'CREATED', ?)",
            (user["id"], total)
        )
        order_id = cur.lastrowid

        # order_items + scala stock
        for it in items:
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, qty) VALUES (?, ?, ?)",
                (order_id, it["id"], it["qty"])
            )
            cur.execute(
                "UPDATE inventory SET qty_on_hand = qty_on_hand - ?, updated_at=CURRENT_TIMESTAMP WHERE product_id = ?",
                (it["qty"], it["id"])
            )

        # svuota carrello DB
        cart_id = get_or_create_cart_id(user["id"])
        cur.execute("DELETE FROM cart_items WHERE cart_id = ?", (cart_id,))

        conn.commit()
        conn.close()

    except Exception as e:
        conn.rollback()
        conn.close()
        return f"Errore checkout: {str(e)}", 400

    # --- STRIPE CHECKOUT SESSION + REDIRECT ---
    base_url = os.environ.get("BASE_URL", "http://127.0.0.1:5000")

    # passiamo session_id a success per eventuale debug/visualizzazione
    success_url = base_url + "/pay/success?session_id={CHECKOUT_SESSION_ID}"
    cancel_url = base_url + "/pay/cancel"

    session_checkout = create_checkout_session(
        order_id=order_id,
        total_eur=float(total),
        user_id=user["id"],
        success_url=success_url,
        cancel_url=cancel_url
    )

    # salva stripe_session_id sull'ordine
    conn2 = get_db()
    conn2.execute(
        "UPDATE orders SET stripe_session_id = ? WHERE id = ?",
        (session_checkout["id"], order_id)
    )
    conn2.commit()
    conn2.close()

    return redirect(session_checkout.url, code=303)


@shop_bp.route("/pay/success")
def pay_success():
    # Nota: lo “stato PAID” lo settiamo SOLO col webhook.
    return render_template("pay_success.html")


@shop_bp.route("/pay/cancel")
def pay_cancel():
    return render_template("pay_cancel.html")