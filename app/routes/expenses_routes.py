from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.repositories.account_repositories import AccountRepository
from app.schema.expenses_schema import ExpenseCreate, ExpenseUpdate, ValidationError
from app.services.expenses_services import ExpenseServices
from app.utils.common_utils import error, success, login_required, get_json_object

expenses_bp = Blueprint("expenses_bp", __name__)

@expenses_bp.post("/")
@jwt_required()
@login_required
def adding_expense():
    user_id = get_jwt_identity()
    data = get_json_object()
    try:
        payload = ExpenseCreate(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400
    data = payload.model_dump()

    result, error_msg, status = ExpenseServices.adding_expense(data, user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("Expense added successfully", result)), status


@expenses_bp.get("/")
@jwt_required()
@login_required
def getting_expenses():
    user_id = get_jwt_identity()
    try:
        page = max(int(request.args.get("page", 1)), 1)
        per_page = min(max(int(request.args.get("per_page", 20)), 1), 100)
    except (TypeError, ValueError):
        return jsonify(error("page and per_page must be integers", 400)[0]), 400
    search = request.args.get("search", "").strip() or None
    sort = request.args.get("sort", "date_desc")
    if sort not in ("date_desc", "amount_desc", "title"):
        return jsonify(error("sort must be date_desc, amount_desc, or title", 400)[0]), 400
    if search and len(search) > 100:
        return jsonify(error("search must be at most 100 characters", 400)[0]), 400
    result, error_msg, status = ExpenseServices.get_expenses_page(user_id, page, per_page, search, sort)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("Expenses retrieved successfully", result)), status


@expenses_bp.get("/summary")
@jwt_required()
@login_required
def getting_expense_summary():
    user_id = get_jwt_identity()
    result, error_msg, status = ExpenseServices.get_summary(user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("Expense summary retrieved successfully", result)), status


@expenses_bp.get("/all")
@jwt_required()
@login_required
def getting_all_expenses():
    user_id = get_jwt_identity()
    account = AccountRepository.find_by_user_id(user_id)
    if not account or account.role not in ("ADMIN", "SUPER ADMIN"):
        return jsonify(error("Admin only", 403)[0]), 403
    result, error_msg, status = ExpenseServices.get_all_expenses()
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success("All expenses retrieved successfully", result)), status


@expenses_bp.put("/<int:expense_id>")
@jwt_required()
@login_required
def update_expense(expense_id):
    user_id = get_jwt_identity()
    data = get_json_object()

    try:
        payload = ExpenseUpdate(**data)
    except ValidationError as e:
        error_msgs = [err["msg"] for err in e.errors()]
        return jsonify(error(error_msgs[0], 400)[0]), 400
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return jsonify(error("At least one expense field must be provided", 400)[0]), 400

    result, error_msg, status = ExpenseServices.update_expense(expense_id, data, user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@expenses_bp.delete("/<int:expense_id>")
@jwt_required()
@login_required
def delete_expense(expense_id):
    user_id = get_jwt_identity()

    result, error_msg, status = ExpenseServices.delete_expense(expense_id, user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status


@expenses_bp.delete("/")
@jwt_required()
@login_required
def delete_all_expenses():
    user_id = get_jwt_identity()
    result, error_msg, status = ExpenseServices.delete_all_expenses(user_id)
    if error_msg:
        return jsonify(error(error_msg, status)[0]), status
    return jsonify(success(result)), status
