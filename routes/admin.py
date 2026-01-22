from flask import Blueprint, render_template, request, redirect, url_for
from db import get_db
from helpers import current_user, is_admin

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin")
def admin_dashboard():
    user = current_user()
    if not is_admin(user):
        return "Accesso negato", 403

    conn = get_db()
    products = conn.execute("""
        SELECT p.*, COALESCE(i.qty_on_hand, 0) AS qty_on_hand
        FROM products p
        LEFT JOIN inventory i ON i.product_id = p.id
        ORDER BY p.id DESC
    """).fetchall()
    conn.close()

    return render_template("admin.html", products=products)

@admin_bp.route("/admin/add_product", methods=["POST"])
def admin_add_product():
    user = current_user()
    if not is_admin(user):
        return "Accesso negato", 403

    sku = request.form.get("sku", "").strip()
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip()
    image_url = request.form.get("image_url", "").strip()
    price_raw = request.form.get("price", "").strip()

    if not sku or not name or not description or not category or not image_url or not price_raw:
        return redirect(url_for("admin.admin_dashboard"))

    try:
        price = float(price_raw)
        if price <= 0:
            return redirect(url_for("admin.admin_dashboard"))
    except ValueError:
        return redirect(url_for("admin.admin_dashboard"))

    conn = get_db()
    cur = conn.cursor()

    # crea prodotto
    cur.execute(
        "INSERT INTO products (sku, name, description, category, image_url, price, is_active) VALUES (?, ?, ?, ?, ?, ?, 1)",
        (sku, name, description, category, image_url, price)
    )
    product_id = cur.lastrowid

    # crea stock (0 di default)
    cur.execute("INSERT INTO inventory (product_id, qty_on_hand) VALUES (?, ?)", (product_id, 0))

    conn.commit()
    conn.close()

    return redirect(url_for("admin.admin_dashboard"))

@admin_bp.route("/admin/toggle_product/<int:product_id>", methods=["POST"])
def admin_toggle_product(product_id):
    user = current_user()
    if not is_admin(user):
        return "Accesso negato", 403

    conn = get_db()
    p = conn.execute("SELECT is_active FROM products WHERE id = ?", (product_id,)).fetchone()
    if p:
        new_val = 0 if p["is_active"] == 1 else 1
        conn.execute("UPDATE products SET is_active = ? WHERE id = ?", (new_val, product_id))
        conn.commit()
    conn.close()

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/set_stock/<int:product_id>", methods=["POST"])
def admin_set_stock(product_id):
    user = current_user()
    if not is_admin(user):
        return "Accesso negato", 403

    qty_raw = request.form.get("qty_on_hand", "").strip()
    try:
        qty = int(qty_raw)
        if qty < 0:
            return redirect(url_for("admin.admin_dashboard"))
    except ValueError:
        return redirect(url_for("admin.admin_dashboard"))

    conn = get_db()
    existing = conn.execute("SELECT product_id FROM inventory WHERE product_id = ?", (product_id,)).fetchone()
    if existing:
        conn.execute(
            "UPDATE inventory SET qty_on_hand = ?, updated_at=CURRENT_TIMESTAMP WHERE product_id = ?",
            (qty, product_id)
        )
    else:
        conn.execute("INSERT INTO inventory (product_id, qty_on_hand) VALUES (?, ?)", (product_id, qty))
    conn.commit()
    conn.close()

    return redirect(url_for("admin.admin_dashboard"))