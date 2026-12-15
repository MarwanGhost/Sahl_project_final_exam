"""Sign up / log in / log out with bearer-token sessions."""
import hashlib
import re
import secrets

from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from database import execute, fetch_one
from utils import VISITOR_ID_RE, error, get_json_dict

auth_bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^\S+@\S+\.\S+$")


def current_user():
    """Return the user row for the Authorization: Bearer <token> header, or None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    return fetch_one(
        """SELECT u.email, u.name, u.governorate FROM sessions s
           JOIN users u ON u.email = s.email WHERE s.token = %s""",
        (header[7:].strip(),),
    )


def actor_for(user):
    """The id a signed-in account's favorites and activity are stored under (private to it)."""
    return "u_" + hashlib.sha256(user["email"].encode()).hexdigest()[:32]


def request_actor(visitor_id=None):
    """Who is asking: (actor id, user). A signed-in account always wins over the browser's
    anonymous visitor id; a guest falls back to the visitor id (or None if it is invalid)."""
    user = current_user()
    if user:
        return actor_for(user), user
    visitor = str(visitor_id or "")
    return (visitor if VISITOR_ID_RE.match(visitor) else None), None


def _session(user):
    token = secrets.token_urlsafe(32)
    execute("INSERT INTO sessions (token, email) VALUES (%s, %s)", (token, user["email"]))
    return jsonify({
        "success": True,
        "token": token,
        "user": {"name": user["name"], "email": user["email"], "governorate": user["governorate"]},
    })


@auth_bp.route("/api/auth/signup", methods=["POST"])
def signup():
    d = get_json_dict()
    name = str(d.get("name") or "").strip()
    email = str(d.get("email") or "").strip().lower()
    password = str(d.get("password") or "")
    gov = str(d.get("governorate") or "Cairo").strip() or "Cairo"
    if not name:
        return error("Please enter your full name.")
    if not EMAIL_RE.match(email):
        return error("Please enter a valid email address.")
    if len(password) < 8:
        return error("Password must be at least 8 characters.")
    if fetch_one("SELECT 1 FROM users WHERE email = %s", (email,)):
        return error("An account with this email already exists.", 409)
    execute(
        "INSERT INTO users (email, name, password_hash, governorate) VALUES (%s,%s,%s,%s)",
        (email, name, generate_password_hash(password), gov),
    )
    execute(
        """INSERT INTO seller_subscriptions (user_email, plan_name, started_at, expires_at)
           VALUES (%s,'Free',CURRENT_DATE,CURRENT_DATE + 30)
           ON CONFLICT (user_email) DO NOTHING""",
        (email,),
    )
    return _session({"email": email, "name": name, "governorate": gov})


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    d = get_json_dict()
    email = str(d.get("email") or "").strip().lower()
    password = str(d.get("password") or "")
    user = fetch_one("SELECT email, name, governorate, password_hash FROM users WHERE email = %s", (email,))
    if not user or not check_password_hash(user["password_hash"], password):
        return error("Incorrect email or password.", 401)
    return _session(user)


@auth_bp.route("/api/auth/logout", methods=["POST"])
def logout():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        execute("DELETE FROM sessions WHERE token = %s", (header[7:].strip(),))
    return jsonify({"success": True})
