# input rules
# format checks
# required fields

# email valid?
# password length?
# phone format?
    
from enum import Enum
from typing import Optional

class ValidationError(str, Enum):
    USER_EXISTS = "User already exists , use login instead"
    USER_NOT_FOUND = "User not found"

class AccountValidator:
    @staticmethod
    def validate_user_exists(user) -> Optional[str]:
        """Returns error if user missing, None if exists."""
        if not user:
            return ValidationError.USER_NOT_FOUND.value
        return None

    @staticmethod
    def validate_user_not_exists(user) -> Optional[str]:
        """Returns error if user exists, None if not."""
        if user:
            return ValidationError.USER_EXISTS.value
        return None
