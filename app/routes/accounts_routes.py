from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required, unset_jwt_cookies
from flask_limiter.errors import RateLimitExceeded

from app.extensions.extensions import limiter
from app.schema.accounts_schema import AccountUpdate, ValidationError
from app.services.account_services import AccountServices
from app.repositories.account_repositories import AccountRepository
from app.utils.common_utils import admin_required, error, success, login_required, get_json_object

account_bp = Blueprint("account_bp", __name__)


@account_bp.errorhandler(RateLimitExceeded)
def handle_rate_limit(e):
    return jsonify(error("Rate limit exceeded. Please wait.", 429)[0]), 429


@account_bp.get("/me")
@jwt_required()
@login_required
def get_account():
    user_id = get_jwt_identity()
    result, error_msg, status = AccountServices(repo=AccountRepository).get_account(user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("Account retrieved successfully", result)), status


@account_bp.put("/me")
@jwt_required()
@login_required
def update_account():
    user_id = get_jwt_identity()
    data = get_json_object()
    try:
        payload = AccountUpdate(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return jsonify(error("At least one account field must be provided", 400)[0]), 400

    result, error_msg, status = AccountServices(repo=AccountRepository).update_account(user_id, data)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    response = jsonify(success(result))
    if data.get("password"):
        unset_jwt_cookies(response)
    return response, status


@account_bp.delete("/me")
@limiter.limit("3 per minute")
@jwt_required()
@login_required
def delete_account():
    user_id = get_jwt_identity()
    result, error_msg, status = AccountServices(repo=AccountRepository).delete_account(user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status

    response = jsonify(success(result))
    response.status_code = status
    unset_jwt_cookies(response)
    return response


@account_bp.get("/")
@jwt_required()
@admin_required
@login_required
def get_all_account():
    result, error_msg, status = AccountServices(repo=AccountRepository).get_all_account()
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("Accounts retrieved successfully", result)), status