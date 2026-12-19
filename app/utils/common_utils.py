from datetime import datetime, timezone
from functools import wraps
import secrets
import random
from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity
from app.extensions.extensions import database
from app.models.accounts import Account
from app.models.login import Login
import hashlib
from werkzeug.exceptions import BadRequest


def get_json_object():
    payload = request.get_json()
    if not isinstance(payload, dict):
        raise BadRequest("JSON request body must be an object.")
    return payload


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def success(message, data=None):
    return {"success": True, "message": message, "data": data}


def error(message, status_code=400):
    return {"success": False, "error": str(message)}, status_code


def get_time(data):
    if data is None:
        return datetime.now(timezone.utc)
    try:
        parsed = data if isinstance(data, datetime) else datetime.fromisoformat(str(data).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise ValueError("Date must be a valid ISO-8601 datetime") from None


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = get_jwt_identity()
        user = database.session.get(Account, user_id)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        if user.role not in ("ADMIN", "SUPER ADMIN"):
            return jsonify({"success": False, "error": "Admin only"}), 403
        return fn(*args, **kwargs)
    return wrapper


def super_admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = get_jwt_identity()
        user = database.session.get(Account, user_id)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        if user.role != "SUPER ADMIN":
            return jsonify({"success": False, "error": "Super Admin only"}), 403
        return fn(*args, **kwargs)
    return wrapper


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = get_jwt_identity()
        user = database.session.get(Account, user_id)
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        if not user.is_email_verified:
            return jsonify({"success": False, "error": "Email not verified"}), 403
        login_session = Login.query.filter_by(user_id=user_id, is_login=True).first()
        if not login_session:
            return jsonify({"success": False, "error": "Login session not found"}), 401
        return fn(*args, **kwargs)
    return wrapper


ROLE_LEVEL = {
    "USER": 1,
    "ADMIN": 2,
    "SUPER ADMIN": 3,
}


def generate_Otp():
    return secrets.randbelow(900000) + 100000
