import os
import stripe


def _require_env(name: str) -> str:
    v = os.environ.get(name)
    if not v:
        raise RuntimeError(f"Missing env var: {name}")
    return v


def create_checkout_session(order_id: int, total_eur: float, user_id: int, success_url: str, cancel_url: str):
    stripe.api_key = _require_env("STRIPE_SECRET_KEY")

    session = stripe.checkout.Session.create(
        mode="payment",
        line_items=[
            {
                "price_data": {
                    "currency": "eur",
                    "product_data": {
                        "name": f"Ordine #{order_id}",
                    },
                    "unit_amount": int(round(total_eur * 100)),  # centesimi
                },
                "quantity": 1,
            }
        ],
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "order_id": str(order_id),
            "user_id": str(user_id),
        },
    )
    return session