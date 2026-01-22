import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db

from extensions import limiter

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per minute")  # evita spam di registrazioni
def register():
    if request.method == "GET":
        return render_template("register.html", error=None)

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not full_name or not email or not password:
        return render_template("register.html", error="Compila tutti i campi.")

    password_hash = generate_password_hash(password)

    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO users (email, full_name, password_hash) VALUES (?, ?, ?)",
            (email, full_name, password_hash)
        )
        conn.commit()
        conn.close()
    except sqlite3.IntegrityError:
        return render_template("register.html", error="Email già registrata.")

    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")  # brute force protection
def login():
    if request.method == "GET":
        return render_template("login.html", error=None)

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Email o password non corretti.")

    session["user_id"] = user["id"]
    return redirect(url_for("shop.home"))


@auth_bp.route("/logout")
@limiter.limit("30 per minute")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("shop.home"))