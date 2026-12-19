import smtplib
from unittest.mock import MagicMock, patch

from app import database
from app.models.accounts import Account


def create_account(email, is_email_verified=True, role="USER"):
    account = Account(
        user_name="Test User",
        email=email,
        role=role,
        is_email_verified=is_email_verified,
    )
    account.set_password("StrongPass123")
    database.session.add(account)
    database.session.commit()
    return account


def test_bootstrap_super_admin_promotes_verified_account_only_when_none_exists(app):
    account = create_account("admin@example.com")

    result = app.test_cli_runner().invoke(
        args=["bootstrap-super-admin", "ADMIN@example.com"]
    )

    assert result.exit_code == 0
    assert "is now SUPER ADMIN" in result.output
    assert database.session.get(Account, account.id).role == "SUPER ADMIN"


def test_bootstrap_super_admin_rejects_unverified_account(app):
    account = create_account("pending@example.com", is_email_verified=False)

    result = app.test_cli_runner().invoke(
        args=["bootstrap-super-admin", account.email]
    )

    assert result.exit_code == 1
    assert "email must be verified" in result.output
    assert database.session.get(Account, account.id).role == "USER"


def test_bootstrap_super_admin_refuses_when_super_admin_already_exists(app):
    create_account("existing-admin@example.com", role="SUPER ADMIN")
    target = create_account("target@example.com")

    result = app.test_cli_runner().invoke(
        args=["bootstrap-super-admin", target.email]
    )

    assert result.exit_code == 1
    assert "A SUPER ADMIN already exists" in result.output
    assert database.session.get(Account, target.id).role == "USER"


def test_bootstrap_super_admin_rejects_unknown_account(app):
    result = app.test_cli_runner().invoke(
        args=["bootstrap-super-admin", "missing@example.com"]
    )

    assert result.exit_code == 1
    assert "No account found" in result.output


def test_check_services_reports_healthy_dependencies(app):
    connection = MagicMock()
    connection.__enter__.return_value.host.noop.return_value = (250, b"ok")

    with (
        patch("app.commands.limiter.storage.check", return_value=True),
        patch("app.commands.mail.connect", return_value=connection),
    ):
        result = app.test_cli_runner().invoke(args=["check-services"])

    assert result.exit_code == 0
    assert "Database: ok" in result.output
    assert "Rate-limit storage: ok" in result.output
    assert "SMTP: ok" in result.output


def test_check_services_fails_when_smtp_is_unavailable(app):
    with (
        patch("app.commands.limiter.storage.check", return_value=True),
        patch(
            "app.commands.mail.connect",
            side_effect=smtplib.SMTPConnectError(421, b"service unavailable"),
        ),
    ):
        result = app.test_cli_runner().invoke(args=["check-services"])

    assert result.exit_code == 1
    assert "SMTP: failed (SMTPConnectError)" in result.output
    assert "Unhealthy dependencies: SMTP" in result.output
