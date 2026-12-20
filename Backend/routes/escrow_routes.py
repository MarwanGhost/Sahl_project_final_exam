"""Parcel tracking by barcode."""
import hashlib

from flask import Blueprint, jsonify

from database import execute, fetch_all, fetch_one
from routes.auth_routes import current_user
from utils import get_json_dict, error
<<<<<<< HEAD
=======
import delivery
import shipping
>>>>>>> bf63dca (Initial commit)
import recommender

escrow_bp = Blueprint("escrow", __name__)


<<<<<<< HEAD
@escrow_bp.route("/api/track/<code>", methods=["GET"])
def track(code):
    p = fetch_one(
        """SELECT barcode, item, status, origin, destination,
                  estimated_delivery AS "estimatedDelivery"
           FROM parcels WHERE barcode = %s""",
=======
def _iso(value):
    return value.isoformat() if value else None


@escrow_bp.route("/api/track/<code>", methods=["GET"])
def track(code):
    p = fetch_one(
        """SELECT p.barcode, p.item, p.status, p.origin, p.destination,
                  p.estimated_delivery AS "estimatedDelivery",
                  p.price, p.ordered_at, p.dropoff_by, p.eta_date, p.transit_days, p.shipping_fee,
                  o.id AS o_id, o.name AS o_name, o.governorate AS o_gov, o.address AS o_address,
                  d.id AS d_id, d.name AS d_name, d.governorate AS d_gov, d.address AS d_address
           FROM parcels p
           LEFT JOIN stations o ON o.id = p.origin_station_id
           LEFT JOIN stations d ON d.id = p.destination_station_id
           WHERE p.barcode = %s""",
>>>>>>> bf63dca (Initial commit)
        (code.strip().upper(),),
    )
    if not p:
        return error("Tracking code not found", 404)
    history = fetch_all(
        "SELECT event_time AS time, step FROM parcel_history WHERE barcode = %s ORDER BY position",
        (p["barcode"],),
    )
<<<<<<< HEAD
    p["history"] = history
    return jsonify({"success": True, "parcel": p})
=======
    parcel = {
        "barcode": p["barcode"], "item": p["item"], "status": p["status"],
        "origin": p["origin"], "destination": p["destination"],
        "estimatedDelivery": p["estimatedDelivery"], "history": history,
    }
    if p["o_id"] and p["d_id"] and p["eta_date"]:  # parcels with full delivery details
        origin = {"id": p["o_id"], "name": p["o_name"], "governorate": p["o_gov"], "address": p["o_address"]}
        dest = {"id": p["d_id"], "name": p["d_name"], "governorate": p["d_gov"], "address": p["d_address"]}
        parcel["price"] = p["price"]
        parcel["delivery"] = {
            "from": origin, "to": dest,
            "transit_days": p["transit_days"],
            "total_days": shipping.DROPOFF_DAYS + (p["transit_days"] or 0),
            "shipping_fee": p["shipping_fee"],
            "ordered_at": _iso(p["ordered_at"]),
            "dropoff_by": _iso(p["dropoff_by"]),
            "eta": _iso(p["eta_date"]),
            "eta_text": shipping.short_date(p["eta_date"]),
        }
        parcel["timeline"] = shipping.build_timeline({
            "status": p["status"], "origin_name": origin["name"], "destination_name": dest["name"],
            "ordered_at": p["ordered_at"], "dropoff_by": p["dropoff_by"],
            "eta_date": p["eta_date"], "transit_days": p["transit_days"],
        })
    return jsonify({"success": True, "parcel": parcel})


@escrow_bp.route("/api/my-parcels", methods=["GET"])
def my_parcels():
    """The signed-in buyer's parcels, newest first, so they can find their tracking codes."""
    buyer = current_user()
    if not buyer:
        return error("Please sign in first.", 401)
    rows = fetch_all(
        """SELECT p.barcode, p.item, p.status, p.eta_date
           FROM parcels p JOIN orders o ON o.id = p.order_id
           WHERE o.buyer_email = %s ORDER BY p.order_id DESC LIMIT 20""",
        (buyer["email"],),
    )
    parcels = [
        {"barcode": r["barcode"], "item": r["item"], "status": r["status"],
         "eta_text": shipping.short_date(r["eta_date"]) if r["eta_date"] else ""}
        for r in rows
    ]
    return jsonify({"success": True, "parcels": parcels})
>>>>>>> bf63dca (Initial commit)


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
<<<<<<< HEAD
        "SELECT id, title, price, seller_email, seller FROM listings WHERE id = %s",
=======
        "SELECT id, title, price, seller_email, seller, governorate FROM listings WHERE id = %s",
>>>>>>> bf63dca (Initial commit)
        (listing_id,),
    )
    if not listing:
        return error("Product not found", 404)
    payment_method = str(data.get("payment_method") or "Escrow").strip()
<<<<<<< HEAD
    pickup_station = str(data.get("pickup_station") or "").strip()
    total = float(listing["price"])
=======
    destination = delivery.get_station(data.get("pickup_station"))
    if not destination:
        return error("Please choose a pickup station.")
    origin = delivery.find_origin_station(listing["governorate"])
    if not origin:
        return error("No Sahl station is open right now. Please try again later.", 503)
    pickup_station = destination["name"]
    total = float(listing["price"])
    ordered_on = shipping.today_in_egypt()
    plan = shipping.delivery_plan(origin["governorate"], destination["governorate"], ordered_on)
>>>>>>> bf63dca (Initial commit)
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
<<<<<<< HEAD
=======
    barcode = f"SAHL-{10000 + order['id']}"  # 10000+ keeps clear of the SAHL-100x sample codes
    execute(
        """INSERT INTO parcels
               (barcode, item, status, origin, destination, estimated_delivery, order_id,
                origin_station_id, destination_station_id, price, ordered_at, dropoff_by,
                eta_date, transit_days, shipping_fee)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (barcode, listing["title"], shipping.NEW_PARCEL_STATUS, origin["name"], destination["name"],
         plan["eta_text"], order["id"], origin["id"], destination["id"], total, ordered_on,
         plan["dropoff_by"], plan["eta_date"], plan["transit_days"], plan["shipping_fee"]),
    )
    execute(
        "INSERT INTO parcel_history (barcode, position, step, event_time) VALUES (%s,0,%s,%s)",
        (barcode, "Order placed - payment locked in escrow", ordered_on.isoformat()),
    )
>>>>>>> bf63dca (Initial commit)
    execute(
        """INSERT INTO transactions
               (transaction_type, related_order_id, user_email, payment_method,
                amount, payment_status, is_simulated)
           VALUES ('Order',%s,%s,%s,%s,'Successful',TRUE)""",
        (order["id"], buyer["email"], payment_method, total),
    )
    visitor = "u_" + hashlib.sha256(buyer["email"].encode()).hexdigest()[:32]
    # Strength 3 (the strongest). Updates this buyer's CB/CF weights once.
    recommender.record_interaction(visitor, listing_id, recommender.PURCHASE_WEIGHT)
<<<<<<< HEAD
    return jsonify({"success": True, "order": {"id": order["id"], "status": "Pending"}}), 201
=======
    return jsonify({
        "success": True,
        "order": {"id": order["id"], "status": "Pending"},
        "tracking_code": barcode,
        "delivery": delivery.plan_json(origin, destination, plan),
    }), 201
>>>>>>> bf63dca (Initial commit)
