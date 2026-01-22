from flask import Flask, session, render_template
from flask_wtf.csrf import CSRFError

from config import Config
from logging_utils import setup_logging

from db import init_db
from helpers import current_user, get_cart_count_db

from extensions import limiter, csrf

from routes.shop import shop_bp
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.webhook import webhook_bp


def create_app():
    app = Flask(__name__)

    # --- CONFIG BASE ---
    app.secret_key = Config.SECRET_KEY
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=Config.COOKIE_SECURE,  # quando avrai HTTPS metti env COOKIE_SECURE=1
    )

    # --- INIT EXTENSIONS ---
    csrf.init_app(app)
    limiter.init_app(app)

    # --- DB ---
    init_db()

    # --- LOGGING ---
    setup_logging(app)

    # --- CONTEXT PROCESSOR ---
    @app.context_processor
    def inject_user_and_cart():
        user = current_user()
        if user:
            cart_count = get_cart_count_db(user["id"])
        else:
            cart = session.get("cart", {})
            cart_count = sum(cart.values()) if cart else 0
        return dict(user=user, cart_count=cart_count)

    # --- SECURITY HEADERS ---
    @app.after_request
    def set_security_headers(resp):
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        resp.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' https: data:; "
            "style-src 'self'; "
            "script-src 'self'; "
            "base-uri 'self'; "
            "frame-ancestors 'none';"
        )
        return resp

    # --- BLUEPRINTS ---
    app.register_blueprint(shop_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(webhook_bp)  # <- STRIPE WEBHOOK

    # --- ERROR HANDLERS ---
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(e):
        app.logger.exception("Internal Server Error")
        return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return render_template("errors/csrf.html"), 400

    return app


app = create_app()

if __name__ == "__main__":
    # per dev locale; in produzione userai gunicorn
    app.run(debug=Config.FLASK_DEBUG)