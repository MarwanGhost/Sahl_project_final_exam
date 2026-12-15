"""Favorites (the heart button). A favorite is a stronger signal than a view."""
from flask import Blueprint, jsonify, request

import recommender
from database import execute, fetch_all, fetch_one
from queries import LISTING_COLUMNS
from routes.auth_routes import actor_for, current_user
from utils import error, get_json_dict

favorites_bp = Blueprint("favorites", __name__)


@favorites_bp.route("/api/favorites", methods=["GET"])
def get_favorites():
    """Favorites belong to the signed-in account: nobody else can see or change them."""
    user = current_user()
    if not user:
        return error("Please sign in to see your favorites.", 401)
    visitor = actor_for(user)
    rows = fetch_all(
        f"""SELECT {LISTING_COLUMNS} FROM favorites f
            JOIN listings ON listings.id = f.listing_id
            WHERE f.visitor_id = %s ORDER BY f.created_at DESC""",
        (visitor,),
    )
    return jsonify({"success": True, "ids": [r["id"] for r in rows], "listings": rows})


@favorites_bp.route("/api/favorites", methods=["POST"])
def set_favorite():
    """Body: {"listing_id": 5, "favorited": true|false}  (needs the Authorization header)"""
    user = current_user()
    if not user:
        return error("Please sign in to save favorites.", 401)
    visitor = actor_for(user)
    data = get_json_dict()
    try:
        listing_id = int(data.get("listing_id"))
    except (TypeError, ValueError):
        return error("listing_id must be an integer")
    favorited = data.get("favorited", True) is not False

    if favorited:
        # One query: saves it only if the listing exists (no row back = no such listing).
        saved = fetch_one(
            """INSERT INTO favorites (visitor_id, listing_id)
               SELECT %s, id FROM listings WHERE id = %s
               ON CONFLICT (visitor_id, listing_id)
               DO UPDATE SET created_at = favorites.created_at
               RETURNING 1""",
            (visitor, listing_id),
            commit=True,
        )
        if not saved:
            return error("Listing not found", 404)
        execute(
            """INSERT INTO recommendation_events
               (visitor_id,recommended_listing_id,source_listing_id,event_type,success_weight)
               VALUES (%s,%s,NULL,'favorite',2)""",
            (visitor, listing_id),
        )
        recommender.adjust_dynamic_weights("favorite", "content")
    else:
        execute(
            "DELETE FROM favorites WHERE visitor_id = %s AND listing_id = %s",
            (visitor, listing_id),
        )
    recommender.clear_cache()  # a favorite is a strong signal: use it straight away
    return jsonify({"success": True, "favorited": favorited})
