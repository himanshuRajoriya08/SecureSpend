# UNIT TEST

import pytest
from flask import Flask
from app.config.validation import validate_config
from app.config.configuration import ProductionConfig
from app.validations.accounts_validation import AccountValidator
from app.validations.auth_validation import AuthValidator
from app.validations.expenses_validation import ExpenseValidator


class TestAccountValidator:
    def test_validate_user_exists_when_none(self):
        
        user = None
        result = AccountValidator.validate_user_exists(user)
        assert result == "User not found"

    def test_validate_user_exists_when_user(self):
        user = "himanshu"
        result = AccountValidator.validate_user_exists(user)
        assert result == None

    def test_validate_user_not_exists_when_none(self):
        user = None
        result = AccountValidator.validate_user_not_exists(user)
        assert result == None

    def test_validate_user_not_exists_when_user(self):
        user = "himanshu"
        result = AccountValidator.validate_user_not_exists(user)
        assert result == "User already exists , use login instead"

class TestAuthValidator:
    def test_validate_login_exists_when_none(self):
        login = None
        result = AuthValidator.validate_login_exists(login)
        assert result == "No active login session"

    def test_validate_login_exists_when_active(self):
        login = "active_session"
        result = AuthValidator.validate_login_exists(login)
        assert result == None

    def test_validate_login_not_exists_when_none(self):
        login = None
        result = AuthValidator.validate_login_not_exists(login)
        assert result == None

    def test_validate_login_not_exists_when_active(self):
        login = "active_session"
        result = AuthValidator.validate_login_not_exists(login)
        assert result == "Already Logged-in"

    def test_validate_password_reset_exist_when_none(self):
        password_reset = None
        result = AuthValidator.validate_password_reset_exist(password_reset)
        assert result == "No password reset request found"

    def test_validate_password_reset_exist_when_active(self):
        password_reset = "active_request"
        result = AuthValidator.validate_password_reset_exist(password_reset)
        assert result == None

    def test_validate_reset_entry_exist_when_none(self):
        reset_entry = None
        result = AuthValidator.validate_reset_entry_exist(reset_entry)
        assert result == "No password reset entry found"

    def test_validate_reset_entry_exist_when_active(self):
        reset_entry = "active_entry"
        result = AuthValidator.validate_reset_entry_exist(reset_entry)
        assert result == None

    def test_validate_token_rotation_exist_when_none(self):
        token_rotation = None
        result = AuthValidator.validate_token_rotation_exist(token_rotation)
        assert result == "Token expired or revoked. Please login again."

    def test_validate_token_rotation_exist_when_exist(self):
        token_rotation = "existing_token"
        result = AuthValidator.validate_token_rotation_exist(token_rotation)
        assert result == None

    def test_validate_expired_token_exist_when_none(self):
        expired_token = None
        result = AuthValidator.validate_expired_token_exist(expired_token)
        assert result == "No Expired Token Found"

    def test_validate_expired_token_exist_when_exist(self):
        expired_token = "expired_token"
        result = AuthValidator.validate_expired_token_exist(expired_token)
        assert result == None

    def test_validate_revoked_token_exist_when_none(self):
        revoked_token = None
        result = AuthValidator.validate_revoked_token_exist(revoked_token)
        assert result == "No Revoked Token Found"

    def test_validate_revoked_token_exist_when_exist(self):
        revoked_token = "revoked_token"
        result = AuthValidator.validate_revoked_token_exist(revoked_token)
        assert result == None

    def test_validate_account_not_found_when_none(self):
        account = None
        result = AuthValidator.validate_account_not_found(account)
        assert result == "Account not found"

    def test_validate_account_not_found_when_exist(self):
        account = "existing_account"
        result = AuthValidator.validate_account_not_found(account)
        assert result == None

    def test_validate_expired_used_otp_exist_when_none(self):
        otp = None
        result = AuthValidator.validate_expired_used_otp_exist(otp)
        assert result == "No Expired or Used OTP found for this email"

    def test_validate_expired_used_otp_exist_when_exist(self):
        otp = "existing_otp"
        result = AuthValidator.validate_expired_used_otp_exist(otp)
        assert result == None

class TestExpenseValidator:
    def test_validate_expense_exists_when_none(self):
        expense = None    
        result = ExpenseValidator.validate_expense_exists(expense)
        assert result == "Expense Not Found"
        
    def test_validate_expense_exists_when_expense(self):
        expense = "Shopping"
        result = ExpenseValidator.validate_expense_exists(expense)
        assert result == None


def test_production_rejects_process_local_rate_limit_storage():
    app = Flask(__name__)
    app.config.update(
        APP_ENV="production",
        REQUIRED_CONFIGS=["RATELIMIT_STORAGE_URL"],
        RATELIMIT_STORAGE_URL="memory://",
    )

    with pytest.raises(RuntimeError, match="shared rate-limit storage"):
        validate_config(app)


def test_production_requires_https_frontend_url():
    app = Flask(__name__)
    app.config.update(
        APP_ENV="production",
        REQUIRED_CONFIGS=["FRONTEND_URL", "RATELIMIT_STORAGE_URL"],
        FRONTEND_URL="http://example.com",
        RATELIMIT_STORAGE_URL="redis://localhost:6379/0",
    )

    with pytest.raises(RuntimeError, match="absolute HTTPS URL"):
        validate_config(app)


def test_production_requires_redis_rate_limit_storage():
    app = Flask(__name__)
    app.config.update(
        APP_ENV="production",
        REQUIRED_CONFIGS=["RATELIMIT_STORAGE_URL"],
        RATELIMIT_STORAGE_URL="memcached://localhost",
    )

    with pytest.raises(RuntimeError, match="must use Redis"):
        validate_config(app)


def test_production_config_exposes_database_uri_for_required_config_validation():
    assert ProductionConfig.DATABASE_URI == ProductionConfig.SQLALCHEMY_DATABASE_URI
    
    

