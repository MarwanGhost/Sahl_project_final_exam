"""Browse and post ads."""
from urllib.parse import quote_plus

from flask import Blueprint, jsonify

from database import fetch_all, fetch_one
from queries import LISTING_COLUMNS
from routes.auth_routes import current_user
from utils import error, get_json_dict, parse_price

listings_bp = Blueprint("listings", __name__)

CATEGORIES = {"Electronics", "Mobile Phones", "Fashion", "Home & Furniture", "Baby Items"}
CONDITIONS = {"Like New", "Good Condition", "Fair / Used"}


@listings_bp.route("/api/listings", methods=["GET"])
def get_listings():
    # Ads posted by real users first, demo ads after.
    rows = fetch_all(f"SELECT {LISTING_COLUMNS} FROM listings ORDER BY is_seed ASC, id DESC")
    return jsonify({"success": True, "listings": rows})


@listings_bp.route("/api/listings", methods=["POST"])
def create_listing():
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    d = get_json_dict()
    title = str(d.get("title") or "").strip()
    category = str(d.get("category") or "").strip()
    condition = str(d.get("condition") or "").strip()
    gov = str(d.get("governorate") or user["governorate"]).strip()
    if not title:
        return error("Title is required.")
    if category not in CATEGORIES:
        return error("Invalid category.")
    if condition not in CONDITIONS:
        return error("Invalid condition.")
    try:
        price = parse_price(d.get("price"))
    except ValueError as exc:
        return error(str(exc))
    image = f"https://placehold.co/600x450/f1f5f9/0f172a?text={quote_plus(title[:30])}"
    row = fetch_one(
        f"""INSERT INTO listings (title, price, category, governorate, condition, image, seller)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            RETURNING id""",
        (title, price, category, gov, condition, image, user["name"]),
        commit=True,
    )
    listing = fetch_one(f"SELECT {LISTING_COLUMNS} FROM listings WHERE id = %s", (row["id"],))
    return jsonify({"success": True, "listing": listing}), 201
