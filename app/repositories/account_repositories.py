import logging
from app.extensions.extensions import database
from app.models.accounts import Account
from app.models.login import Login
from app.models.token_rotation import TokenRotation

logger = logging.getLogger(__name__)


class AccountRepository:

    @staticmethod
    def find_by_email(email):
        return Account.query.filter_by(email=email).first()

    @staticmethod
    def find_by_user_id(user_id):
        return database.session.get(Account, user_id)

    @staticmethod
    def get_all_data():
        return Account.query.all()

    @staticmethod
    def save(account):
        try:
            database.session.add(account)
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to save account: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def save_password_and_revoke_sessions(account):
        try:
            database.session.add(account)
            database.session.query(Login).filter_by(user_id=account.id).delete(
                synchronize_session=False
            )
            database.session.query(TokenRotation).filter_by(
                user_id=account.id,
                is_revoked=False,
            ).update(
                {TokenRotation.is_revoked: True},
                synchronize_session=False,
            )
            database.session.commit()
            return True, None
        except Exception:
            logger.exception("Failed to update password and revoke sessions")
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def delete(account):
        try:
            database.session.delete(account)
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to delete account: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"
