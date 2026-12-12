"""Hybrid recommendations (content-based + collaborative). See recommender.py."""
from flask import Blueprint, jsonify, request

import recommender
from database import fetch_one
from routes.auth_routes import request_actor
from utils import error, get_json_dict

recommendations_bp = Blueprint("recommendations", __name__)


# How strong each kind of interaction is (a favorite is weighted in recommender.py).
INTERACTION_WEIGHTS = {"view": 1.0, "click": 1.5, "buy_intent": 2.0, "purchase": 4.0}


@recommendations_bp.route("/api/events/view", methods=["POST"])
@recommendations_bp.route("/api/events/interaction", methods=["POST"])
def record_view():
    """Body: {"visitor_id": "...", "listing_id": 5, "type": "view|click|buy_intent|purchase"}"""
    data = get_json_dict()
    visitor, _ = request_actor(data.get("visitor_id"))
    kind = str(data.get("type") or "view")
    if kind not in INTERACTION_WEIGHTS:
        return error("Unknown interaction type")
    weight = INTERACTION_WEIGHTS[kind]
    try:
        listing_id = int(data.get("listing_id"))
    except (TypeError, ValueError):
        return error("listing_id must be an integer")
    if not visitor:
        return error("Invalid visitor_id")
    # One query: records the view only if the listing exists (no row back = no such listing).
    # Looking again refreshes the timestamp so recent interest counts more.
    saved = fetch_one(
        """INSERT INTO listing_views (visitor_id, listing_id, weight)
           SELECT %s, id, %s FROM listings WHERE id = %s
           ON CONFLICT (visitor_id, listing_id) DO UPDATE
               SET created_at = now(),
                   weight = GREATEST(listing_views.weight, EXCLUDED.weight)
           RETURNING 1""",
        (visitor, weight, listing_id),
        commit=True,
    )
    if not saved:
        return error("Listing not found", 404)
    recommender.clear_cache()  # so the next recommendation already counts this interaction
    return jsonify({"success": True})


@recommendations_bp.route("/api/listings/<int:listing_id>/similar", methods=["GET"])
def similar_listings(listing_id):
    debug = request.args.get("debug") == "1"  # ?debug=1 shows the score breakdown
    items = recommender.similar_listings(listing_id, debug=debug)
    if items is None:
        return error("Listing not found", 404)
    return jsonify({"success": True, "listings": items})


@recommendations_bp.route("/api/recommendations", methods=["GET"])
def recommendations():
    visitor, _ = request_actor(request.args.get("visitor_id"))
    if not visitor:
        return error("Invalid visitor_id")
    items, based_on = recommender.recommend_for_visitor(visitor)
    return jsonify({"success": True, "listings": items, "based_on": based_on})
