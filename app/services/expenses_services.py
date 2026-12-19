import logging
from decimal import Decimal
from app.models.expenses import Expenses
from app.repositories.expenses_repositories import ExpensesRepository
from app.validations.expenses_validation import ExpenseValidator
from app.utils.common_utils import get_time

logger = logging.getLogger(__name__)


class ExpenseServices:

    @staticmethod
    def get_summary(user_id):
        earnings, spending, count = ExpensesRepository.get_totals_by_user_id(user_id)
        total_earnings = Decimal(earnings or 0)
        total_spending = Decimal(spending or 0)
        return {
            "total_earnings": f"{total_earnings:.2f}",
            "total_spending": f"{total_spending:.2f}",
            "net_balance": f"{total_earnings - total_spending:.2f}",
            "transaction_count": count,
        }, None, 200

    @staticmethod
    def get_expenses_page(user_id, page=1, per_page=20, search=None, sort="date_desc"):
        pagination = ExpensesRepository.paginate_by_user_id(user_id, page, per_page, search, sort)
        items = [
            {
                "id": item.id,
                "title": item.title,
                "earning": str(item.earning) if item.earning is not None else None,
                "spending": str(item.spending) if item.spending is not None else None,
                "description": item.description,
                "date": item.date.isoformat() if item.date else None,
            }
            for item in pagination.items
        ]
        return {
            "items": items,
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        }, None, 200

    @staticmethod
    def adding_expense(data, user_id):
        earning = data.get("earning")
        spending = data.get("spending")

        if earning is None and spending is None:
            return None, "Either earning or spending must be provided", 400

        expense = Expenses(
            user_id=user_id,
            title=data.get("title"),
            earning=earning,
            spending=spending,
            description=data.get("description"),
            date=get_time(data.get("date")),
        )
        result, error_msg = ExpensesRepository.save(expense)
        if error_msg:
            return None, error_msg, 500
        return {
            "id": expense.id,
            "title": expense.title,
            "earning": str(expense.earning) if expense.earning is not None else None,
            "spending": str(expense.spending) if expense.spending is not None else None,
            "description": expense.description,
            "date": expense.date.isoformat() if expense.date else None,
        }, None, 201

    @staticmethod
    def get_expenses(user_id):
        existing = ExpensesRepository.find_by_user_id(user_id)
        return [
            {
                "id": e.id,
                "title": e.title,
                "earning": str(e.earning) if e.earning is not None else None,
                "spending": str(e.spending) if e.spending is not None else None,
                "description": e.description,
                "date": e.date.isoformat() if e.date else None,
            }
            for e in existing
        ], None, 200

    @staticmethod
    def get_all_expenses(user_id=None):
        existing = ExpensesRepository.get_all_data()
        error = ExpenseValidator.validate_expense_exists(existing)
        if error:
            return None, error, 404

        return [
            {
                "id": e.id,
                "user_id": e.user_id,
                "title": e.title,
                "earning": str(e.earning) if e.earning is not None else None,
                "spending": str(e.spending) if e.spending is not None else None,
                "description": e.description,
                "date": e.date.isoformat() if e.date else None,
            }
            for e in existing
        ], None, 200

    @staticmethod
    def update_expense(expenses_id, data, user_id):
        existing = ExpensesRepository.find_by_expenses_id(expenses_id)
        error = ExpenseValidator.validate_expense_exists(existing)
        if error:
            return None, error, 404

        if existing.user_id != user_id:
            return None, "Expense not found", 404

        if "title" in data and data["title"] is not None:
            existing.title = data.get("title")
        if "earning" in data and data["earning"] is not None:
            existing.earning = data.get("earning")
            existing.spending = None
        elif "spending" in data and data["spending"] is not None:
            existing.spending = data.get("spending")
            existing.earning = None
        if "description" in data and data["description"] is not None:
            existing.description = data.get("description")
        if "date" in data and data["date"] is not None:
            existing.date = get_time(data.get("date"))

        result, error_msg = ExpensesRepository.save(existing)
        if error_msg:
            return None, error_msg, 500
        return "Expense updated", None, 200

    @staticmethod
    def delete_expense(expenses_id, user_id):
        existing = ExpensesRepository.find_by_expenses_id(expenses_id)
        error = ExpenseValidator.validate_expense_exists(existing)
        if error:
            return None, error, 404

        if existing.user_id != user_id:
            return None, "Expense not found", 404

        result, error_msg = ExpensesRepository.delete(existing)
        if error_msg:
            return None, error_msg, 500
        return "Expense deleted", None, 200

    @staticmethod
    def delete_all_expenses(user_id):
        result, error_msg = ExpensesRepository.delete_all_expenses_by_userid(user_id)
        if error_msg:
            return None, error_msg, 500
        return "All expenses deleted", None, 200
