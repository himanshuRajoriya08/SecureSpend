import logging
from app.utils.common_utils import get_time
from app.validations.accounts_validation import AccountValidator

logger = logging.getLogger(__name__)


class AccountServices:

    def __init__(self, repo):
        self.repo = repo

    def get_account(self, user_id):
        existing = self.repo.find_by_user_id(user_id)
        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404

        return {
            "id": existing.id,
            "name": existing.user_name,
            "email": existing.email,
            "date": existing.date.isoformat() if existing.date else None,
            "role": existing.role,
            "is_email_verified": existing.is_email_verified,
        }, None, 200

    def get_all_account(self):
        existing = self.repo.get_all_data()
        if not existing:
            return None, "No accounts found", 404

        return [
            {"id": e.id, "name": e.user_name, "email": e.email, "date": e.date.isoformat() if e.date else None}
            for e in existing
        ], None, 200

    def update_account(self, user_id, data):
        existing = self.repo.find_by_user_id(user_id)
        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404

        if data.get("user_name"):
            existing.user_name = data.get("user_name")
        if data.get("email"):
            new_email = str(data["email"]).casefold()
            if new_email != existing.email.casefold():
                return None, "Email changes require a separate verification flow", 400
            check_email = self.repo.find_by_email(new_email)
            if check_email and check_email.id != user_id:
                return None, "Email already exists", 400
            existing.email = data.get("email")
        password_changed = bool(data.get("password"))
        if password_changed:
            existing.set_password(data.get("password"))
        if data.get("date"):
            existing.date = get_time(data.get("date"))

        if password_changed:
            result, message = self.repo.save_password_and_revoke_sessions(existing)
        else:
            result, message = self.repo.save(existing)
        if not result:
            return None, message, 500
        if password_changed:
            return "Password updated. Please sign in again.", None, 200
        return "User updated successfully", None, 200

    def delete_account(self, user_id):
        existing = self.repo.find_by_user_id(user_id)
        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404

        result, error_msg = self.repo.delete(existing)
        if error_msg:
            return None, error_msg, 500
        return "User deleted successfully", None, 200
