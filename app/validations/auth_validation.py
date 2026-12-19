from enum import Enum
from typing import Optional

class ValidationError(str, Enum):
    LOGIN_EXISTS = "Already Logged-in"
    LOGIN_NOT_FOUND = "No active login session"
    PASSWORD_RESET_NOT_FOUND = "No password reset request found"
    RESET_ENTRY_NOT_FOUND  = "No password reset entry found"
    TOKEN_ROTATION_NOT_fOUND = "Token expired or revoked. Please login again."
    EXPIRED_TOKEN_NOT_FOUND = "No Expired Token Found"
    REVOKED_TOKEN_NOT_FOUND = "No Revoked Token Found"
    ACCOUNT_NOT_FOUND = "Account not found"
    NO_OTP_FOUND = "No Expired or Used OTP found for this email"

class AuthValidator:
    @staticmethod
    def validate_login_exists(login) -> Optional[str]:
        """Returns error if login missing, None if exists."""
        if not login:
            return ValidationError.LOGIN_NOT_FOUND.value
        return None

    @staticmethod
    def validate_login_not_exists(login) -> Optional[str]:
        """Returns error if login exists, None if not."""
        if login:
            return ValidationError.LOGIN_EXISTS.value
        return None
    
    @staticmethod
    def validate_password_reset_exist(reset_password):
        if not reset_password:
            return ValidationError.PASSWORD_RESET_NOT_FOUND.value
        return None
    
    @staticmethod
    def validate_reset_entry_exist(reset_entry):
        if not reset_entry:
            return ValidationError.RESET_ENTRY_NOT_FOUND.value
        return None
    @staticmethod
    def validate_token_rotation_exist(token):
        if not token:
            return ValidationError.TOKEN_ROTATION_NOT_fOUND.value
        return None
    @staticmethod
    def validate_expired_token_exist(token):
        if not token:
            return ValidationError.EXPIRED_TOKEN_NOT_FOUND.value
        return None
    
    @staticmethod
    def validate_revoked_token_exist(token):
        if not token:
            return ValidationError.REVOKED_TOKEN_NOT_FOUND.value
        return None
    
    @staticmethod
    def validate_account_not_found(otp):
        if not otp:
            return ValidationError.ACCOUNT_NOT_FOUND.value
        return None
    
    @staticmethod
    def validate_expired_used_otp_exist(otp):
        if not otp:
            return ValidationError.NO_OTP_FOUND.value
        return None