"""Category and subcategory metadata API."""
from flask import Blueprint, jsonify

from category_system import CATEGORY_SYSTEM

category_bp = Blueprint("categories", __name__)


@category_bp.route("/api/categories", methods=["GET"])
def categories():
    return jsonify({
        "success": True,
        "categories": [
            {
                "name": name,
                "icon": definition["icon"],
                "subcategories": list(definition["subcategories"].keys()),
                "attributes": definition["attributes"],
                "common_attributes": ["Brand", "Model", "Price", "Condition", "Color", "Location", "Description"],
                "keywords": definition["keywords"],
            }
            for name, definition in CATEGORY_SYSTEM.items()
        ],
    })


@category_bp.route("/api/categories/<path:category_name>", methods=["GET"])
def category_detail(category_name):
    definition = CATEGORY_SYSTEM.get(category_name)
    if not definition:
        return jsonify({"success": False, "message": "Category not found"}), 404
    subcategories = {
        name: {
            "suggested_keywords": keywords,
            "attributes": definition["attributes"],
        }
        for name, keywords in definition["subcategories"].items()
    }
    return jsonify({
        "success": True,
        "name": category_name,
        "icon": definition["icon"],
        "subcategories": subcategories,
        "common_attributes": ["Brand", "Model", "Price", "Condition", "Color", "Location", "Description"],
        "keywords": definition["keywords"],
    })
