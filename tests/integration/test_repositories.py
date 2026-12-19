from app.extensions.extensions import database
from app.models.accounts import Account
from app.models.expenses import Expenses
from app.models.login import Login
from app.models.otp_verification import OtpVerification
from app.models.password_reset import PasswordReset
from app.models.token_rotation import TokenRotation
from app.repositories.account_repositories import AccountRepository
from app.repositories.expenses_repositories import ExpensesRepository


def test_account_save_and_find(app):
    account = Account(user_name="Test User", email="test@example.com", role="USER", is_email_verified=True)
    account.set_password("StrongPass1")
    saved, error = AccountRepository.save(account)
    assert saved is True
    assert error is None
    assert AccountRepository.find_by_email("test@example.com").id == account.id


def test_expense_is_owned_by_account(app):
    account = Account(user_name="Owner", email="owner@example.com", role="USER", is_email_verified=True)
    account.set_password("StrongPass1")
    AccountRepository.save(account)
    expense = Expenses(
        user_id=account.id,
        title="Groceries",
        spending="42.50",
        description="Weekly groceries",
    )
    saved, error = ExpensesRepository.save(expense)
    assert saved is True
    assert error is None
    assert ExpensesRepository.find_by_user_id(account.id)[0].id == expense.id


def test_deleting_expense_preserves_account_and_other_expenses(app):
    account = Account(user_name="Owner", email="owner-delete@example.com", role="USER", is_email_verified=True)
    account.set_password("StrongPass1")
    AccountRepository.save(account)

    expenses = [
        Expenses(user_id=account.id, title="First", spending="10.00", description="First expense"),
        Expenses(user_id=account.id, title="Second", spending="20.00", description="Second expense"),
    ]
    for expense in expenses:
        assert ExpensesRepository.save(expense) == (True, None)

    assert ExpensesRepository.delete(expenses[0]) == (True, None)

    assert AccountRepository.find_by_email(account.email) is not None
    remaining = ExpensesRepository.find_by_user_id(account.id)
    assert [expense.title for expense in remaining] == ["Second"]


def test_deleting_account_removes_dependent_records(app):
    account = Account(user_name="Delete User", email="cascade@example.com", role="USER")
    account.set_password("StrongPass1")
    AccountRepository.save(account)

    database.session.add_all(
        [
            Expenses(user_id=account.id, title="Expense", spending="10.00", description="Test"),
            Login(user_id=account.id, is_login=True),
            OtpVerification(
                user_id=account.id,
                email=account.email,
                otp_hashed="hashed-otp",
                purpose="email_verification",
            ),
            PasswordReset(user_id=account.id, token="hashed-reset-token"),
            TokenRotation(
                user_id=account.id,
                token_hashed="hashed-refresh-token",
                ip_address="127.0.0.1",
                user_agent="test",
            ),
        ]
    )
    database.session.commit()

    deleted, error = AccountRepository.delete(account)

    assert deleted is True
    assert error is None
    assert Expenses.query.count() == 0
    assert Login.query.count() == 0
    assert OtpVerification.query.count() == 0
    assert PasswordReset.query.count() == 0
    assert TokenRotation.query.count() == 0
