from app.services.expenses_services import ExpenseServices
from app.schema.expenses_schema import ExpenseCreate, ExpenseUpdate
from pydantic import ValidationError
import pytest
from app.utils.common_utils import get_time


def test_expense_requires_one_amount():
    with pytest.raises(ValidationError):
        ExpenseCreate(title="Test", description="Test")


def test_expense_rejects_both_amounts():
    with pytest.raises(ValidationError):
        ExpenseCreate(title="Test", description="Test", earning="10", spending="5")


def test_expense_update_rejects_both_amounts():
    with pytest.raises(ValidationError):
        ExpenseUpdate(earning="10", spending="5")


@pytest.mark.parametrize(
    "values",
    [
        {"title": "   ", "description": "valid", "spending": "2.00"},
        {"title": "x" * 201, "description": "valid", "spending": "2.00"},
        {"title": "valid", "description": "x" * 501, "spending": "2.00"},
        {"title": "valid", "description": "valid", "spending": "0"},
    ],
)
def test_expense_create_rejects_invalid_text_and_amount(values):
    with pytest.raises(ValidationError):
        ExpenseCreate(**values)


def test_invalid_datetime_is_not_silently_replaced():
    with pytest.raises(ValueError, match="ISO-8601"):
        get_time("yesterday-ish")
