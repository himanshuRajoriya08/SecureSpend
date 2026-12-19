# Business logic
# Workflow
# Rules
# Combining multiple repos

# check user exists
# hash password
# create user

from app.utils.common_utils import get_time
from app.validations.accounts_validation import AccountValidator


class AccountServices:

    def __init__(self, repo):
            self.repo = repo

    def get_account(self, data):
        existing = self.repo.find_by_user_id(data)

        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404  # DATA, ERROR, STATUS CODE

        list = {
            "id": existing.id,
            "name": existing.user_name,
            "email": existing.email,
            "date": existing.date,
        }
        return list, None, 200  # DATA, ERROR, STATUS CODE

   
    def get_all_account(self):
        existing = self.repo.get_all_data()

        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404  # DATA, ERROR, STATUS CODE

        list = [
            {"id": e.id, "name": e.user_name, "email": e.email, "date": e.date}
            for e in existing
        ]
        return list, None, 200  # DATA, ERROR, STATUS CODE

   
    def update_account(self, user_id, data):
        existing = self.repo.find_by_user_id(user_id)

        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404  # DATA, ERROR, STATUS CODE

        if data.get("user_name"):
            existing.user_name = data.get("user_name")
        if data.get("email"):
            check_email = self.repo.find_by_email(data.get("email"))
            if check_email:
                return None, "Email already exists", 400  # DATA, ERROR, STATUS CODE
            existing.email = data.get("email")
        if data.get("password"):
            existing.set_password(data.get("password"))
        if data.get("date"):
            existing.date = get_time(data.get("date"))

        result , message = self.repo.save(existing)
        if not result:
            return None, message, 500
        return "User updated Successfully", None, 200  # DATA, ERROR, STATUS CODE

   
    def delete_account(self, user_id):
        existing = self.repo.find_by_user_id(user_id)

        error = AccountValidator.validate_user_exists(existing)
        if error:
            return None, error, 404  # DATA, ERROR, STATUS CODE

        result, error_msg, status = self.repo.delete(existing)
        if error_msg:
            return None, error_msg, status
        return "User deleted Successfully", None, 200  # DATA, ERROR, STATUS CODE
