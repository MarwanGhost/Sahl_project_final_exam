"""Browse and post ads."""
import base64
import binascii
from datetime import date
from urllib.parse import quote_plus

from flask import Blueprint, jsonify, Response
from psycopg2 import Binary
from psycopg2.extras import Json

from database import execute, fetch_all, fetch_one
from queries import LISTING_COLUMNS
from routes.auth_routes import current_user
from utils import error, get_json_dict, parse_price
import recommender
from category_system import CATEGORY_SYSTEM, COMMON_ATTRIBUTES, normalize_keywords
from routes.subscription_routes import ensure_subscription

listings_bp = Blueprint("listings", __name__)

CONDITIONS = {"Like New", "Good Condition", "Fair / Used"}
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024


def decode_image_payload(payload):
    if not payload:
        return None, None
    if not isinstance(payload, str) or "," not in payload:
        raise ValueError("Invalid image upload.")
    header, encoded = payload.split(",", 1)
    if not header.startswith("data:image/") or ";base64" not in header:
        raise ValueError("Invalid image upload.")
    content_type = header[5:].split(";", 1)[0].lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise ValueError("Only JPEG, PNG, and WebP images are allowed.")
    try:
        image_data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Invalid image upload.")
    if len(image_data) > MAX_IMAGE_BYTES:
        raise ValueError("Image must be 5 MB or smaller.")
    return image_data, content_type


def parse_category_fields(d):
    category = str(d.get("category") or "").strip()
    subcategory = str(d.get("subcategory") or "").strip()
    if category not in CATEGORY_SYSTEM:
        raise ValueError("Invalid category.")
    if subcategory not in CATEGORY_SYSTEM[category]["subcategories"]:
        raise ValueError("Invalid subcategory.")
    raw_keywords = d.get("keywords") or []
    if isinstance(raw_keywords, str):
        raw_keywords = raw_keywords.split(",")
    keywords = normalize_keywords(raw_keywords)
    if not keywords:
        raise ValueError("Add at least one keyword.")
    attributes = d.get("attributes") or {}
    if not isinstance(attributes, dict):
        raise ValueError("Invalid product attributes.")
    allowed_attributes = set(COMMON_ATTRIBUTES) | set(CATEGORY_SYSTEM[category]["attributes"])
    allowed_attributes.update({"Description"})
    filtered_attributes = {
        str(key).strip(): str(value).strip()
        for key, value in attributes.items()
        if str(key).strip() in allowed_attributes and str(value).strip()
    }
    return category, subcategory, keywords, filtered_attributes


def sync_listing_keywords(listing_id, keywords):
    execute("DELETE FROM listing_keywords WHERE listing_id = %s", (listing_id,))
    for keyword in keywords:
        execute(
            "INSERT INTO listing_keywords (listing_id, keyword) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            (listing_id, keyword),
        )


@listings_bp.route("/api/listings", methods=["GET"])
def get_listings():
    # Only active products appear in the marketplace.
    rows = fetch_all(
        f"SELECT {LISTING_COLUMNS} FROM listings WHERE status='Active' "
        "ORDER BY is_seed ASC, id DESC"
    )
    return jsonify({"success": True, "listings": rows})


@listings_bp.route("/api/listings/mine", methods=["GET"])
def get_my_listings():
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    rows = fetch_all(
        f"SELECT {LISTING_COLUMNS} FROM listings "
        "WHERE seller_email = %s ORDER BY id DESC",
        (user["email"],),
    )
    return jsonify({"success": True, "listings": rows})


@listings_bp.route("/api/listings/<int:listing_id>/image", methods=["GET"])
def get_listing_image(listing_id):
    row = fetch_one(
        "SELECT image_data, image_content_type FROM listings WHERE id = %s",
        (listing_id,),
    )
    if not row or not row["image_data"]:
        return error("Image not found.", 404)
    data = bytes(row["image_data"])
    content_type = row["image_content_type"] or "application/octet-stream"
    return Response(data, mimetype=content_type, headers={"Cache-Control": "public, max-age=86400"})


@listings_bp.route("/api/listings", methods=["POST"])
def create_listing():
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    subscription = ensure_subscription(user["email"])
    if not subscription:
        return error("Choose a subscription plan before publishing a product.", 403)
    if date.fromisoformat(subscription["expires_at"]) < date.today():
        return error("Your subscription has expired. Renew or choose a plan before publishing.", 403)
    d = get_json_dict()
    title = str(d.get("title") or "").strip()
    condition = str(d.get("condition") or "").strip()
    gov = str(d.get("governorate") or user["governorate"]).strip()
    try:
        category, subcategory, keywords, attributes = parse_category_fields(d)
    except ValueError as exc:
        return error(str(exc))
    if not title:
        return error("Title is required.")
    if condition not in CONDITIONS:
        return error("Invalid condition.")
    try:
        price = parse_price(d.get("price"))
    except ValueError as exc:
        return error(str(exc))

    image_data = None
    content_type = None
    image_payload = d.get("image")
    if image_payload:
        try:
            image_data, content_type = decode_image_payload(image_payload)
        except ValueError as exc:
            return error(str(exc))

    fallback = f"https://placehold.co/600x450/f1f5f9/0f172a?text={quote_plus(title[:30])}"
    row = fetch_one(
        f"""INSERT INTO listings (title, price, category, subcategory, governorate, condition, keywords, attributes, image, image_data, image_content_type, seller, seller_email)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING id""",
        (title, price, category, subcategory, gov, condition, ", ".join(keywords), Json(attributes), fallback,
         Binary(image_data) if image_data else None, content_type, user["name"], user["email"]),
        commit=True,
    )
    if image_data:
        execute(
            "UPDATE listings SET image = %s WHERE id = %s",
            (f"/api/listings/{row['id']}/image", row["id"]),
        )
    sync_listing_keywords(row["id"], keywords)
    listing = fetch_one(f"SELECT {LISTING_COLUMNS} FROM listings WHERE id = %s", (row["id"],))
    recommender.clear_cache()
    return jsonify({"success": True, "listing": listing}), 201


@listings_bp.route("/api/listings/<int:listing_id>", methods=["PUT"])
def update_listing(listing_id):
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    owned = fetch_one(
        "SELECT id FROM listings WHERE id = %s AND seller_email = %s",
        (listing_id, user["email"]),
    )
    if not owned:
        return error("Product not found or you do not have permission to edit it.", 404)

    d = get_json_dict()
    title = str(d.get("title") or "").strip()
    condition = str(d.get("condition") or "").strip()
    gov = str(d.get("governorate") or "").strip()
    try:
        category, subcategory, keywords, attributes = parse_category_fields(d)
    except ValueError as exc:
        return error(str(exc))
    if not title:
        return error("Title is required.")
    if condition not in CONDITIONS:
        return error("Invalid condition.")
    try:
        price = parse_price(d.get("price"))
    except ValueError as exc:
        return error(str(exc))

    image_data = None
    content_type = None
    if d.get("image"):
        try:
            image_data, content_type = decode_image_payload(d["image"])
        except ValueError as exc:
            return error(str(exc))

    if image_data:
        execute(
            """UPDATE listings
               SET title=%s, price=%s, category=%s, subcategory=%s, governorate=%s, condition=%s, keywords=%s, attributes=%s,
                   image=%s, image_data=%s, image_content_type=%s
               WHERE id=%s AND seller_email=%s""",
            (title, price, category, subcategory, gov, condition, ", ".join(keywords), Json(attributes),
             f"/api/listings/{listing_id}/image",
             Binary(image_data), content_type, listing_id, user["email"]),
        )
    else:
        execute(
            """UPDATE listings
               SET title=%s, price=%s, category=%s, subcategory=%s, governorate=%s, condition=%s, keywords=%s, attributes=%s
               WHERE id=%s AND seller_email=%s""",
            (title, price, category, subcategory, gov, condition, ", ".join(keywords), Json(attributes), listing_id, user["email"]),
        )

    sync_listing_keywords(listing_id, keywords)
    listing = fetch_one(f"SELECT {LISTING_COLUMNS} FROM listings WHERE id = %s", (listing_id,))
    recommender.clear_cache()
    return jsonify({"success": True, "listing": listing})


@listings_bp.route("/api/listings/<int:listing_id>", methods=["DELETE"])
def delete_listing(listing_id):
    user = current_user()
    if not user:
        return error("Please sign in first.", 401)
    owned = fetch_one(
        "SELECT id FROM listings WHERE id = %s AND seller_email = %s",
        (listing_id, user["email"]),
    )
    if not owned:
        return error("Product not found or you do not have permission to delete it.", 404)
    execute("DELETE FROM listings WHERE id = %s", (listing_id,))
    recommender.clear_cache()
    return jsonify({"success": True})
