"""Parcel tracking by barcode."""
import hashlib

from flask import Blueprint, jsonify

from database import execute, fetch_all, fetch_one
from routes.auth_routes import current_user
from utils import get_json_dict, error
import recommender

escrow_bp = Blueprint("escrow", __name__)


@escrow_bp.route("/api/track/<code>", methods=["GET"])
def track(code):
    p = fetch_one(
        """SELECT barcode, item, status, origin, destination,
                  estimated_delivery AS "estimatedDelivery"
           FROM parcels WHERE barcode = %s""",
        (code.strip().upper(),),
    )
    if not p:
        return error("Tracking code not found", 404)
    history = fetch_all(
        "SELECT event_time AS time, step FROM parcel_history WHERE barcode = %s ORDER BY position",
        (p["barcode"],),
    )
    p["history"] = history
    return jsonify({"success": True, "parcel": p})


@escrow_bp.route("/api/orders", methods=["POST"])
def create_order():
    buyer = current_user()
    if not buyer:
        return error("Please sign in first.", 401)
    data = get_json_dict()
    try:
        listing_id = int(data.get("listing_id"))
    except (TypeError, ValueError):
        return error("listing_id is required")
    listing = fetch_one(
        "SELECT id, title, price, seller_email, seller FROM listings WHERE id = %s",
        (listing_id,),
    )
    if not listing:
        return error("Product not found", 404)
    payment_method = str(data.get("payment_method") or "Escrow").strip()
    pickup_station = str(data.get("pickup_station") or "").strip()
    total = float(listing["price"])
    order = fetch_one(
        """INSERT INTO orders
               (buyer_email, seller_email, listing_id, product_name, total_price,
                payment_method, payment_status, order_status, pickup_station)
           VALUES (%s,%s,%s,%s,%s,%s,'Successful','Pending',%s)
           RETURNING id""",
        (buyer["email"], listing["seller_email"] or listing["seller"],
         listing_id, listing["title"], total, payment_method, pickup_station),
        commit=True,
    )
    execute(
        """INSERT INTO transactions
               (transaction_type, related_order_id, user_email, payment_method,
                amount, payment_status, is_simulated)
           VALUES ('Order',%s,%s,%s,%s,'Successful',TRUE)""",
        (order["id"], buyer["email"], payment_method, total),
    )
    visitor = "u_" + hashlib.sha256(buyer["email"].encode()).hexdigest()[:32]
    execute(
        """INSERT INTO listing_views (visitor_id, listing_id, weight)
           VALUES (%s,%s,3)
           ON CONFLICT (visitor_id, listing_id)
           DO UPDATE SET weight=GREATEST(listing_views.weight,3),
                         created_at=now()""",
        (visitor, listing_id),
    )
    execute(
        """INSERT INTO recommendation_events
           (visitor_id,recommended_listing_id,source_listing_id,event_type,success_weight)
           VALUES (%s,%s,NULL,'purchase',3)""",
        (visitor, listing_id),
    )
    recommender.adjust_dynamic_weights("purchase", "content")
    return jsonify({"success": True, "order": {"id": order["id"], "status": "Pending"}}), 201
