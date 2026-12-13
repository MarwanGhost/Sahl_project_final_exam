"""Simple simulated seller subscription plans."""
from datetime import date, timedelta

from flask import Blueprint, jsonify

from database import execute, fetch_all, fetch_one
from routes.auth_routes import current_user
from utils import error, get_json_dict

subscription_bp = Blueprint("subscriptions", __name__)

PLANS = {
    "Free": {"price": 0, "duration": 30},
    "Basic": {"price": 99, "duration": 60},
    "Premium": {"price": 199, "duration": 90},
    "Business": {"price": 399, "duration": 180},
}


def ensure_subscription(email):
    subscription = fetch_one(
        """SELECT plan_name, to_char(started_at, 'YYYY-MM-DD') AS started_at,
                  to_char(expires_at, 'YYYY-MM-DD') AS expires_at
           FROM seller_subscriptions WHERE user_email = %s""",
        (email,),
    )
    if subscription:
        return subscription
    execute(
        """INSERT INTO seller_subscriptions (user_email, plan_name, started_at, expires_at)
           VALUES (%s, 'Free', CURRENT_DATE, CURRENT_DATE + 30)
           ON CONFLICT (user_email) DO NOTHING""",
        (email,),
    )
    return fetch_one(
        """SELECT plan_name, to_char(started_at, 'YYYY-MM-DD') AS started_at,
                  to_char(expires_at, 'YYYY-MM-DD') AS expires_at
           FROM seller_subscriptions WHERE user_email = %s""",
        (email,),
    )


def get_plans():
    rows = fetch_all(
        "SELECT name, price, duration_days, is_active FROM subscription_plans ORDER BY price"
    )
    if not rows:
        return PLANS
    return {
        row["name"]: {
            "price": float(row["price"]),
            "duration": int(row["duration_days"]),
            "is_active": bool(row["is_active"]),
        }
        for row in rows
    }


@subscription_bp.route("/api/subscription", methods=["GET"])
def get_subscription():
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    subscription = ensure_subscription(user["email"])
    if not subscription:
        return error("Could not initialize your subscription. Please try again.", 503)
    expires = date.fromisoformat(subscription["expires_at"])
    remaining = max(0, (expires - date.today()).days)
    return jsonify({
        "success": True,
        "plans": get_plans(),
        "subscription": {**subscription, "remaining_days": remaining},
    })


@subscription_bp.route("/api/subscription/activate", methods=["POST"])
def activate_subscription():
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    data = get_json_dict()
    plan_name = str(data.get("plan_name") or "").strip()
    plans = get_plans()
    if plan_name not in plans:
        return error("Invalid subscription plan.")
    plan = plans[plan_name]
    if not plan.get("is_active", True):
        return error("This subscription plan is not currently available.")
    if plan["price"] > 0:
        payment_method = str(data.get("payment_method") or "").strip()
        if payment_method not in {"Credit/Debit Card", "Digital Wallet"}:
            return error("Select a valid payment method.")
    else:
        payment_method = "Free"
    start = date.today()
    expires = start + timedelta(days=int(plan["duration"]))
    execute(
        """INSERT INTO seller_subscriptions
               (user_email, plan_name, started_at, expires_at, updated_at)
           VALUES (%s,%s,%s,%s,now())
           ON CONFLICT (user_email) DO UPDATE
           SET plan_name=EXCLUDED.plan_name,
               started_at=EXCLUDED.started_at,
               expires_at=EXCLUDED.expires_at,
               updated_at=now()""",
        (user["email"], plan_name, start, expires),
    )
    execute(
        """INSERT INTO transactions
               (transaction_type, user_email, payment_method, amount, payment_status, is_simulated)
           VALUES ('Subscription',%s,%s,%s,'Successful',TRUE)""",
        (user["email"], payment_method, float(plan["price"])),
    )
    return jsonify({
        "success": True,
        "message": f"{plan_name} plan activated successfully.",
        "renewed": True,
        "subscription": {
            "plan_name": plan_name,
            "started_at": start.isoformat(),
            "expires_at": expires.isoformat(),
            "remaining_days": int(plan["duration"]),
        },
    })
