import os
import stripe
from flask import Blueprint, request, current_app

from db import get_db
from extensions import csrf

webhook_bp = Blueprint("webhook", __name__)


@webhook_bp.route("/webhook", methods=["POST"])
@csrf.exempt  # IMPORTANTISSIMO: Stripe non manda CSRF token, quindi va escluso
def stripe_webhook():
    stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")

    endpoint_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
    if not endpoint_secret:
        return "Missing STRIPE_WEBHOOK_SECRET", 500

    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except ValueError:
        return "Invalid payload", 400
    except stripe.error.SignatureVerificationError:
        return "Invalid signature", 400

    # Evento più importante per “paid”
    if event["type"] == "checkout.session.completed":
        session_obj = event["data"]["object"]
        order_id = (session_obj.get("metadata") or {}).get("order_id")
        payment_status = session_obj.get("payment_status")
        payment_intent = session_obj.get("payment_intent")

        if order_id and payment_status == "paid":
            try:
                conn = get_db()
                conn.execute(
                    """
                    UPDATE orders
                    SET status='PAID',
                        paid_at=CURRENT_TIMESTAMP,
                        payment_intent_id=?
                    WHERE id=? AND status!='PAID'
                    """,
                    (payment_intent, int(order_id))
                )
                conn.commit()
                conn.close()
            except Exception:
                current_app.logger.exception("Webhook: failed to update order to PAID")
                return "DB error", 500

    return "", 200