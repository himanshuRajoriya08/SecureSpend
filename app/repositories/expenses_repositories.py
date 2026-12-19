import logging
from sqlalchemy import or_, func, desc
from app.extensions.extensions import database
from app.models.expenses import Expenses

logger = logging.getLogger(__name__)


class ExpensesRepository:

    @staticmethod
    def find_by_user_id(user_id):
        return Expenses.query.filter(Expenses.user_id == str(user_id)).all()

    @staticmethod
    def find_by_expenses_id(expenses_id):
        return database.session.get(Expenses, expenses_id)

    @staticmethod
    def get_all_data():
        return Expenses.query.all()

    @staticmethod
    def get_totals_by_user_id(user_id):
        return database.session.query(
            func.coalesce(func.sum(Expenses.earning), 0),
            func.coalesce(func.sum(Expenses.spending), 0),
            func.count(Expenses.id),
        ).filter(Expenses.user_id == str(user_id)).one()

    @staticmethod
    def paginate_by_user_id(user_id, page=1, per_page=20, search=None, sort="date_desc"):
        query = Expenses.query.filter(Expenses.user_id == str(user_id))
        if search:
            pattern = f"%{search}%"
            query = query.filter(or_(Expenses.title.ilike(pattern), Expenses.description.ilike(pattern)))
        if sort == "amount_desc":
            query = query.order_by(desc(func.coalesce(Expenses.earning, Expenses.spending)))
        elif sort == "title":
            query = query.order_by(Expenses.title.asc())
        else:
            query = query.order_by(Expenses.date.desc())
        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def save(expense):
        try:
            database.session.add(expense)
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to save expense: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def delete(expense):
        try:
            database.session.delete(expense)
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to delete expense: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def delete_all_expenses_by_userid(user_id):
        try:
            database.session.query(Expenses).filter_by(user_id=user_id).delete()
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to delete all expenses: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"

    delete_all_expanses_by_userid = delete_all_expenses_by_userid
