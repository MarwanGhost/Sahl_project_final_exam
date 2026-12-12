import math
import re

from flask import jsonify, request


def error(message, status=400):
    return jsonify({"success": False, "message": message}), status


def get_json_dict():
    """Return the JSON body as a dict, or {} if missing/malformed/not an object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def parse_price(value):
    """Parse a positive, finite price. Raises ValueError on bad input."""
    if isinstance(value, bool) or value is None:
        raise ValueError("Price is required")
    try:
        price = float(value)
    except (TypeError, ValueError):
        raise ValueError("Price must be a number")
    if not math.isfinite(price) or price <= 0:
        raise ValueError("Price must be a positive number")
    return price


VISITOR_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
