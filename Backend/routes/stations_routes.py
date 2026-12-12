from flask import Blueprint, jsonify

from database import fetch_all

stations_bp = Blueprint("stations", __name__)


@stations_bp.route("/api/stations", methods=["GET"])
def get_stations():
    rows = fetch_all(
        "SELECT id, name, governorate, address, status FROM stations ORDER BY sort_order, name"
    )
    return jsonify({"success": True, "stations": rows})
