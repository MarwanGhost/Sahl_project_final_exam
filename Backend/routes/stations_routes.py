<<<<<<< HEAD
from flask import Blueprint, jsonify

from database import fetch_all
=======
from flask import Blueprint, jsonify, request

import delivery
import shipping
from database import fetch_all, fetch_one
from utils import error
>>>>>>> bf63dca (Initial commit)

stations_bp = Blueprint("stations", __name__)


@stations_bp.route("/api/stations", methods=["GET"])
def get_stations():
    rows = fetch_all(
        "SELECT id, name, governorate, address, status FROM stations ORDER BY sort_order, name"
    )
    return jsonify({"success": True, "stations": rows})
<<<<<<< HEAD
=======


@stations_bp.route("/api/shipping/estimate", methods=["GET"])
def shipping_estimate():
    """Where an item will travel, how long it takes, what it costs and when it arrives.
    /api/shipping/estimate?listing_id=12&station_id=st-nasr"""
    try:
        listing_id = int(request.args.get("listing_id", ""))
    except ValueError:
        return error("listing_id is required")
    listing = fetch_one("SELECT id, governorate FROM listings WHERE id = %s", (listing_id,))
    if not listing:
        return error("Product not found", 404)
    destination = delivery.get_station(request.args.get("station_id"))
    if not destination:
        return error("Choose a pickup station.")
    origin = delivery.find_origin_station(listing["governorate"])
    if not origin:
        return error("No Sahl station is open right now.", 503)
    plan = shipping.delivery_plan(origin["governorate"], destination["governorate"], shipping.today_in_egypt())
    return jsonify({"success": True, "delivery": delivery.plan_json(origin, destination, plan)})
>>>>>>> bf63dca (Initial commit)
