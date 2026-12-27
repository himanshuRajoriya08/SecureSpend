import logging

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import (
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
)
from flask_limiter.errors import RateLimitExceeded

from app.extensions.extensions import jwt, limiter, mail
from flask_mail import Message
from app.schema.accounts_schema import AccountRegister, ValidationError
from app.schema.auth_schema import LoginSchema, ResetPassword, VerifyingEmail
from app.services.auth_services import AuthServices, LoginServices
from app.utils.common_utils import (
    admin_required,
    error,
    success,
    login_required,
    super_admin_required,
    get_json_object,
)

auth_bp = Blueprint("auth_bp", __name__)
logger = logging.getLogger(__name__)
PASSWORD_RESET_RESPONSE = (
    "If an account exists for this address, we will attempt to send password reset instructions."
)


def auth_rate_limit_key():
    payload = request.get_json(silent=True)
    email = payload.get("email", "") if isinstance(payload, dict) else ""
    normalized_email = email.strip().casefold()[:120] if isinstance(email, str) else ""
    return f"{request.remote_addr or 'unknown'}:{normalized_email}"


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    user_id = jwt_payload.get("sub")
    token_type = jwt_payload.get("type")
    if token_type == "access":
        return jsonify({"message": "ACCESS_TOKEN_EXPIRED"}), 401
    if token_type == "refresh":
        if user_id:
            AuthServices.logout(user_id, None)
        response = jsonify(success("Session expired. Please login again."))
        unset_jwt_cookies(response)
        return response, 401
    return jsonify({"message": "TOKEN_EXPIRED"}), 401


@auth_bp.errorhandler(RateLimitExceeded)
def handle_rate_limit(e):
    return jsonify(error("Rate limit exceeded. Please wait.", 429)[0]), 429


@auth_bp.post("/verify_email")
@limiter.limit("3 per hour", key_func=auth_rate_limit_key)
@limiter.limit("10 per hour")
def verify_email():
    data = get_json_object()
    email = data.get("email")
    if not email:
        return jsonify(error("Email is required", 400)[0]), 400
    try:
        payload = VerifyingEmail(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400

    result, error_msg, status = AuthServices.verify_email(payload.email)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result or "If this address can be verified, instructions will be sent.")), status


@auth_bp.post("/register")
@limiter.limit("3 per minute")
def register():
    data = get_json_object()
    try:
        payload = AccountRegister(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400

    result, error_msg, status = AuthServices.create_account(payload.model_dump())
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.post("/login")
@limiter.limit("5 per minute", key_func=auth_rate_limit_key)
@limiter.limit("20 per hour")
def login_account():
    data = get_json_object()
    ip_address = request.remote_addr
    user_agent = str(request.user_agent)

    try:
        payload = LoginSchema(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400

    data_result, error_msg, status = AuthServices.login(payload.model_dump(), ip_address, user_agent)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status

    response = jsonify(success("Login successful"))
    response.status_code = status
    set_access_cookies(response, data_result["access_token"])
    set_refresh_cookies(response, data_result["refresh_token"])
    return response


@auth_bp.post("/logout")
@limiter.limit("3 per minute")
@jwt_required()
@login_required
def logout_account():
    cookie = request.cookies.get("refresh_token_cookie")
    user_id = get_jwt_identity()
    result, error_msg, status = AuthServices.logout(user_id, cookie)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status

    response = jsonify(success(result))
    response.status_code = status
    unset_jwt_cookies(response)
    return response


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
@login_required
def refresh_token():

    user_id = get_jwt_identity()
    ip_address = request.remote_addr
    user_agent = str(request.user_agent)
    refresh_token_cookie = request.cookies.get("refresh_token_cookie")
    if not refresh_token_cookie:
        return jsonify(error("Refresh token is missing", 401)[0]), 401

    result, error_msg, status = AuthServices.refresh_token(user_id, ip_address, user_agent, refresh_token_cookie)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status

    response = jsonify(success("Token refreshed successfully"))
    response.status_code = status
    set_access_cookies(response, encoded_access_token=result["access_token"])
    set_refresh_cookies(response, encoded_refresh_token=result["refresh_token"])
    return response


@auth_bp.delete("/expired_rotate_token")
@jwt_required()
@login_required
@super_admin_required
def delete_expired_rotate_token():
    result, error_msg, status = AuthServices.deleting_expired_token()
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.delete("/revoked_rotate_token")
@jwt_required()
@login_required
@super_admin_required
def delete_revoked_rotate_token():
    result, error_msg, status = AuthServices.deleting_revoked_token()
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.delete("/delete_expired_used_otp")
@jwt_required()
@login_required
@super_admin_required
def delete_expired_used_otp():
    result, error_msg, status = AuthServices.deleting_expired_used_otp()
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.get("/me")
@jwt_required()
@login_required
def get_logged_in():
    user_id = get_jwt_identity()
    result, error_msg, status = LoginServices.get_login(user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("Logged in user", result)), status


@auth_bp.get("/")
@jwt_required()
@admin_required
@login_required
def get_all_logged_in():
    result, error_msg, status = LoginServices.get_all_login()
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("All users", result)), status


@auth_bp.post("/promote/<string:target_id>")
@jwt_required()
@admin_required
@login_required
def promote(target_id):
    current_id = get_jwt_identity()
    result, error_msg, status = AuthServices.checking_admin_and_promote(current_id, target_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.post("/disparage/<string:target_id>")
@jwt_required()
@admin_required
@login_required
def disparage(target_id):
    current_id = get_jwt_identity()
    result, error_msg, status = AuthServices.checking_admin_and_disparage(current_id, target_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.post("/forgot_password")
@limiter.limit("2 per minute", key_func=auth_rate_limit_key)
@limiter.limit("10 per hour")
def forgot_password():
    data = get_json_object()
    try:
        payload = VerifyingEmail(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400
    email = payload.email

    result, error_msg, status = AuthServices.checking_user_and_forgot_password(email)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status

    if result is not None:
        msg = Message(
            subject="Password Reset",
            sender=current_app.config.get("MAIL_DEFAULT_SENDER"),
            recipients=[email],
        )
        frontend_url = current_app.config.get("FRONTEND_URL", "http://localhost:5000").rstrip("/")
        reset_url = f"{frontend_url}/auth/reset_password#token={result}"
        msg.body = f"Use this link to reset your password: {reset_url} (valid for 15 minutes)"
        try:
            mail.send(msg)
        except Exception:
            # Keep SMTP outages from making account existence observable.
            logger.exception("Failed to send password reset email")

    return jsonify(success(PASSWORD_RESET_RESPONSE)), status


@auth_bp.post("/reset_password")
@limiter.limit("5 per minute")
def reset_password():
    data = get_json_object()
    try:
        payload = ResetPassword(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400

    result, error_msg, status = AuthServices.reset_password(payload.token, payload.password)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@auth_bp.get("/reset_password")
def reset_password_page():
    return current_app.send_static_file("reset_password.html")
