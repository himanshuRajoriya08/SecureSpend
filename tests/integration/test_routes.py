# INTEGRATION TEST

import pytest
from unittest.mock import patch
from app.extensions.extensions import database
from app.extensions.extensions import limiter
from redis.exceptions import ConnectionError as RedisConnectionError
from app.models.accounts import Account
from app.models.login import Login
from app.models.token_rotation import TokenRotation
from app.models.password_reset import PasswordReset
from app.models.expenses import Expenses
from app.utils.common_utils import hash_token
from datetime import datetime, timedelta, timezone


@pytest.mark.route
def test_healthcheck_reports_database_available(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


@pytest.mark.route
def test_healthcheck_rejects_database_without_application_schema(client, app):
    with app.app_context():
        database.drop_all()
        database.session.remove()

    response = client.get("/healthz")

    assert response.status_code == 503
    assert response.get_json() == {"status": "unhealthy"}


@pytest.mark.route
def test_healthcheck_reports_rate_limit_storage_failure(client):
    with patch.object(
        limiter.storage,
        "check",
        side_effect=RedisConnectionError("Redis unavailable"),
    ):
        response = client.get("/healthz")

    assert response.status_code == 503
    assert response.get_json() == {"status": "unhealthy"}


@pytest.mark.route
def test_expenses_require_authentication(client):
    response = client.get("/expenses/")
    assert response.status_code == 401


@pytest.mark.route
def test_login_sets_auth_cookies(client, app):
    with app.app_context():
        account = Account(
            user_name="Login Test",
            email="login@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    response = client.post(
        "/auth/login",
        json={"email": "login@example.com", "password": "StrongPass1"},
    )

    assert response.status_code == 200
    assert response.get_json()["success"] is True
    assert response.get_json()["data"] is None
    cookies = response.headers.getlist("Set-Cookie")
    assert any("access_token_cookie=" in cookie for cookie in cookies)
    assert any("refresh_token_cookie=" in cookie for cookie in cookies)


@pytest.mark.route
def test_login_rejects_extra_data_after_json(client):
    response = client.post(
        "/auth/login",
        data='{"email":"login@example.com","password":"StrongPass1"}\n{"extra":"object"}',
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == "Invalid JSON request body. Send exactly one valid JSON object."


@pytest.mark.route
def test_login_rate_limit_key_handles_non_string_email(client):
    response = client.post(
        "/auth/login",
        json={"email": {"unexpected": "object"}, "password": "StrongPass1"},
    )

    assert response.status_code == 400


@pytest.mark.route
def test_logout_revokes_session_even_without_refresh_cookie(client, app):
    with app.app_context():
        account = Account(
            user_name="Logout Test",
            email="logout@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()
        user_id = account.id

    login_response = client.post(
        "/auth/login",
        json={"email": "logout@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200
    client.delete_cookie("refresh_token_cookie", path="/auth/")

    response = client.post("/auth/logout")

    assert response.status_code == 200
    with app.app_context():
        assert Login.query.filter_by(user_id=user_id).first() is None
        assert TokenRotation.query.filter_by(user_id=user_id, is_revoked=False).count() == 0


@pytest.mark.route
def test_login_uses_same_error_for_unknown_and_wrong_password(client, app):
    with app.app_context():
        account = Account(
            user_name="Login Test",
            email="known@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    unknown = client.post(
        "/auth/login",
        json={"email": "unknown@example.com", "password": "StrongPass1"},
    )
    wrong_password = client.post(
        "/auth/login",
        json={"email": "known@example.com", "password": "WrongPass1"},
    )

    assert unknown.status_code == wrong_password.status_code == 401
    assert unknown.get_json()["error"] == wrong_password.get_json()["error"]


@pytest.mark.route
def test_forgot_password_does_not_disclose_unknown_account(client):
    response = client.post(
        "/auth/forgot_password",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 200
    assert response.get_json()["message"] == (
        "If an account exists for this address, we will attempt to send password reset instructions."
    )


@pytest.mark.route
def test_forgot_password_uses_same_response_for_existing_account(client, app):
    with app.app_context():
        account = Account(
            user_name="Reset User",
            email="reset-visible@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    with patch("app.routes.auth_routes.mail.send") as send_email:
        response = client.post(
            "/auth/forgot_password",
            json={"email": "reset-visible@example.com"},
        )

    assert response.status_code == 200
    assert response.get_json()["message"] == (
        "If an account exists for this address, we will attempt to send password reset instructions."
    )
    reset_email = send_email.call_args.args[0]
    assert "/auth/reset_password#token=" in reset_email.body


@pytest.mark.route
def test_forgot_password_delivery_failure_does_not_disclose_account(client, app):
    with app.app_context():
        account = Account(
            user_name="Reset User",
            email="reset-delivery@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    with patch("app.routes.auth_routes.mail.send", side_effect=OSError("SMTP unavailable")):
        existing = client.post(
            "/auth/forgot_password",
            json={"email": "reset-delivery@example.com"},
        )
        unknown = client.post(
            "/auth/forgot_password",
            json={"email": "unknown-delivery@example.com"},
        )

    assert existing.status_code == unknown.status_code == 200
    assert existing.get_json()["message"] == unknown.get_json()["message"]


@pytest.mark.route
def test_password_reset_email_link_opens_reset_form(client):
    response = client.get("/auth/reset_password")

    assert response.status_code == 200
    assert "Choose a new password" in response.get_data(as_text=True)


@pytest.mark.route
def test_email_verification_response_does_not_disclose_existing_account(client, app):
    with app.app_context():
        account = Account(
            user_name="Verified User",
            email="verified@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    with patch("app.services.auth_services.mail.send"):
        unknown = client.post(
            "/auth/verify_email",
            json={"email": "new@example.com"},
        )
        existing = client.post(
            "/auth/verify_email",
            json={"email": "verified@example.com"},
        )

    assert unknown.status_code == existing.status_code == 200
    assert unknown.get_json()["message"] == existing.get_json()["message"]


@pytest.mark.route
def test_email_verification_delivery_failure_does_not_disclose_account(client, app):
    with app.app_context():
        account = Account(
            user_name="Verified User",
            email="verified-delivery@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    with patch("app.services.auth_services.mail.send", side_effect=OSError("SMTP unavailable")):
        pending = client.post(
            "/auth/verify_email",
            json={"email": "pending-delivery@example.com"},
        )
        verified = client.post(
            "/auth/verify_email",
            json={"email": "verified-delivery@example.com"},
        )

    assert pending.status_code == verified.status_code == 200
    assert pending.get_json()["message"] == verified.get_json()["message"]


@pytest.mark.route
def test_password_reset_revokes_existing_sessions(client, app):
    with app.app_context():
        account = Account(
            user_name="Reset Test",
            email="reset@example.com",
            is_email_verified=True,
        )
        account.set_password("OldPass123")
        database.session.add(account)
        database.session.flush()
        user_id = account.id
        database.session.add(Login(user_id=user_id, is_login=True))
        database.session.add(
            TokenRotation(
                user_id=user_id,
                token_hashed="unused-hash",
                is_revoked=False,
                expire_at=datetime.now(timezone.utc) + timedelta(days=1),
                ip_address="127.0.0.1",
                user_agent="test",
            )
        )
        token = "random-reset-token-with-more-than-32-characters"
        database.session.add(
            PasswordReset(
                user_id=user_id,
                token=hash_token(token),
                expires=datetime.now(timezone.utc) + timedelta(minutes=10),
            )
        )
        database.session.commit()

    response = client.post(
        "/auth/reset_password",
        json={"token": token, "password": "NewStrongPass123"},
    )

    assert response.status_code == 200
    with app.app_context():
        account = database.session.get(Account, user_id)
        assert account.verify_password("NewStrongPass123")
        assert Login.query.filter_by(user_id=user_id).first() is None
        assert TokenRotation.query.filter_by(user_id=user_id, is_revoked=False).count() == 0


@pytest.mark.route
def test_account_password_change_revokes_sessions_and_clears_cookies(client, app):
    with app.app_context():
        account = Account(
            user_name="Password Change",
            email="change-password@example.com",
            is_email_verified=True,
        )
        account.set_password("OldPass123")
        database.session.add(account)
        database.session.commit()
        user_id = account.id

    login_response = client.post(
        "/auth/login",
        json={"email": "change-password@example.com", "password": "OldPass123"},
    )
    assert login_response.status_code == 200

    response = client.put(
        "/accounts/me",
        json={"password": "NewStrongPass123"},
    )

    assert response.status_code == 200
    assert client.get_cookie("access_token_cookie") is None
    with app.app_context():
        assert Login.query.filter_by(user_id=user_id).first() is None
        assert TokenRotation.query.filter_by(user_id=user_id, is_revoked=False).count() == 0


@pytest.mark.route
def test_cookie_csrf_uses_access_and_refresh_csrf_cookies(client, app):
    with app.app_context():
        app.config["JWT_COOKIE_CSRF_PROTECT"] = True
        account = Account(
            user_name="CSRF Test",
            email="csrf@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    login_response = client.post(
        "/auth/login",
        json={"email": "csrf@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200
    assert login_response.get_json()["data"] is None

    refresh_csrf = client.get_cookie("csrf_refresh_token")
    refresh_response = client.post(
        "/auth/refresh",
        headers={"X-CSRF-TOKEN": refresh_csrf.value},
    )
    assert refresh_response.status_code == 200
    assert refresh_response.get_json()["data"] is None

    access_csrf = client.get_cookie("csrf_access_token")
    logout_response = client.post(
        "/auth/logout",
        headers={"X-CSRF-TOKEN": access_csrf.value},
    )
    assert logout_response.status_code == 200


@pytest.mark.route
def test_user_cannot_run_global_token_cleanup(client, app):
    with app.app_context():
        account = Account(
            user_name="Regular User",
            email="regular@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    login_response = client.post(
        "/auth/login",
        json={"email": "regular@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200

    response = client.delete("/auth/expired_rotate_token")

    assert response.status_code == 403


@pytest.mark.route
def test_summary_aggregates_all_transactions(client, app):
    with app.app_context():
        account = Account(
            user_name="Summary User",
            email="summary@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.flush()
        database.session.add_all(
            [
                Expenses(user_id=account.id, title="Salary", earning="1000.50", description="Income"),
                Expenses(user_id=account.id, title="Rent", spending="400.25", description="Housing"),
            ]
        )
        database.session.commit()

    login_response = client.post(
        "/auth/login",
        json={"email": "summary@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200

    response = client.get("/expenses/summary")

    assert response.status_code == 200
    assert response.get_json()["data"] == {
        "total_earnings": "1000.50",
        "total_spending": "400.25",
        "net_balance": "600.25",
        "transaction_count": 2,
    }


@pytest.mark.route
def test_switching_transaction_type_clears_previous_amount(client, app):
    with app.app_context():
        account = Account(
            user_name="Update User",
            email="update@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.flush()
        expense = Expenses(
            user_id=account.id,
            title="Refund",
            spending="25.00",
            description="Original spending",
        )
        database.session.add(expense)
        database.session.commit()
        expense_id = expense.id

    login_response = client.post(
        "/auth/login",
        json={"email": "update@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200

    response = client.put(
        f"/expenses/{expense_id}",
        json={"earning": "25.00"},
    )

    assert response.status_code == 200
    with app.app_context():
        updated = database.session.get(Expenses, expense_id)
        assert str(updated.earning) == "25.00"
        assert updated.spending is None


@pytest.mark.route
def test_cross_user_expense_update_is_not_found(client, app):
    with app.app_context():
        owner = Account(
            user_name="Owner",
            email="expense-owner@example.com",
            is_email_verified=True,
        )
        owner.set_password("StrongPass1")
        other_user = Account(
            user_name="Other",
            email="expense-other@example.com",
            is_email_verified=True,
        )
        other_user.set_password("StrongPass1")
        database.session.add_all([owner, other_user])
        database.session.flush()
        expense = Expenses(
            user_id=owner.id,
            title="Private",
            spending="10.00",
            description="Private",
        )
        database.session.add(expense)
        database.session.commit()
        expense_id = expense.id

    login_response = client.post(
        "/auth/login",
        json={"email": "expense-other@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200

    response = client.put(
        f"/expenses/{expense_id}",
        json={"title": "Changed"},
    )

    assert response.status_code == 404


@pytest.mark.route
def test_empty_expense_delete_is_idempotent(client, app):
    with app.app_context():
        account = Account(
            user_name="Empty User",
            email="empty@example.com",
            is_email_verified=True,
        )
        account.set_password("StrongPass1")
        database.session.add(account)
        database.session.commit()

    login_response = client.post(
        "/auth/login",
        json={"email": "empty@example.com", "password": "StrongPass1"},
    )
    assert login_response.status_code == 200

    response = client.delete("/expenses/")

    assert response.status_code == 200
    