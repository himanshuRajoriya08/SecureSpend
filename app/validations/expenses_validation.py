from enum import Enum
from typing import Optional


class ValidationError(str, Enum):
    EXPENSE_NOT_FOUND = "Expense Not Found"


class ExpenseValidator:
    @staticmethod
    def validate_expense_exists(expense) -> Optional[str]:
        if not expense:
            return ValidationError.EXPENSE_NOT_FOUND.value
        return None
