"""Hybrid recommendations (content-based + collaborative). See recommender.py."""
from flask import Blueprint, jsonify, request

import recommender
from database import execute, fetch_one
from routes.auth_routes import request_actor
from utils import error, get_json_dict

recommendations_bp = Blueprint("recommendations", __name__)


# How strong each kind of interaction is (a favorite is weighted in recommender.py).
INTERACTION_WEIGHTS = {"view": 1.0, "favorite": 2.0, "click": 1.0, "buy_intent": 1.0, "purchase": 3.0}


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
    if kind in {"favorite", "purchase"}:
        execute(
            """INSERT INTO recommendation_events
               (visitor_id,recommended_listing_id,source_listing_id,event_type,success_weight)
               VALUES (%s,%s,NULL,%s,%s)""",
            (visitor, listing_id, kind, INTERACTION_WEIGHTS[kind]),
        )
    recommender.clear_cache()  # so the next recommendation already counts this interaction
    return jsonify({"success": True})


@recommendations_bp.route("/api/recommendations/event", methods=["POST"])
def record_recommendation_event():
    data = get_json_dict()
    visitor, _ = request_actor(data.get("visitor_id"))
    if not visitor:
        return error("Invalid visitor_id")
    try:
        recommended_id = int(data.get("recommended_listing_id"))
        source_id = int(data.get("source_listing_id")) if data.get("source_listing_id") else None
    except (TypeError, ValueError):
        return error("Invalid recommendation listing id")
    event_type = str(data.get("event_type") or "view").lower()
    if event_type not in {"view", "favorite", "purchase", "click"}:
        return error("Invalid recommendation event")
    success_weight = {"view": 1.0, "click": 1.0, "favorite": 2.0, "purchase": 3.0}[event_type]
    execute(
        """INSERT INTO recommendation_events
           (visitor_id,recommended_listing_id,source_listing_id,event_type,success_weight)
           VALUES (%s,%s,%s,%s,%s)""",
        (visitor, recommended_id, source_id, event_type, success_weight),
    )
    favored_side = "collaborative"
    if source_id:
        snap = recommender.snapshot_public()
        source = snap["by_id"].get(source_id)
        candidate = snap["by_id"].get(recommended_id)
        if source and candidate:
            content = recommender.content_score(source, candidate)
            scores = recommender.hybrid_scores(source, snap["listings"], snap["interactions"])

            collaborative = scores.get(recommended_id, {}).get("collaborative", 0)
            favored_side = "collaborative" if collaborative >= content else "content"
    recommender.adjust_dynamic_weights(event_type, favored_side)
    recommender.clear_cache()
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
