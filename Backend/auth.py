import secrets
from functools import wraps

from flask import request

from database import execute, fetch_one
from utils import error


def public_user(user):
    return {
        "name": user["name"],
        "email": user["email"],
        "phone": user["phone"],
        "governorate": user["governorate"],
    }


def issue_token(email):
    token = secrets.token_urlsafe(32)
    execute("INSERT INTO sessions (token, email) VALUES (%s, %s)", (token, email))
    return token


def get_bearer_token():
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() == "bearer" and token:
        return token.strip()
    return None


def login_required(view):
    """Require 'Authorization: Bearer <token>'; passes the user as `current_user`."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        token = get_bearer_token()
        user = None
        if token:
            user = fetch_one(
                """SELECT u.name, u.email, u.phone, u.governorate
                   FROM sessions s JOIN users u ON u.email = s.email
                   WHERE s.token = %s""",
                (token,),
            )
        if not user:
            return error("Authentication required", 401)
        return view(*args, current_user=user, **kwargs)

    return wrapper