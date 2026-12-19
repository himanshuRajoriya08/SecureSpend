import pytest
from flask_migrate import upgrade
from sqlalchemy import inspect, text

from app import createApp
from app.extensions.extensions import database


@pytest.mark.route
def test_legacy_schema_upgrade_preserves_rows_and_backfills_required_fields():
    app = createApp()

    with app.app_context():
        upgrade(directory="migrations", revision="0ae66804b6ac")
        database.session.execute(
            text(
                "INSERT INTO account_data "
                "(id, user_name, email, role, is_email_verified, password, date) "
                "VALUES (:id, :name, :email, :role, :verified, :password, :created)"
            ),
            {
                "id": "migration-user",
                "name": "Migration User",
                "email": "migration@example.com",
                "role": "USER",
                "verified": True,
                "password": "hashed-password",
                "created": "2026-01-01 00:00:00",
            },
        )
        database.session.execute(
            text("INSERT INTO login_data (user_id, is_login) VALUES (:user_id, :is_login)"),
            {"user_id": "migration-user", "is_login": True},
        )
        database.session.execute(
            text(
                "INSERT INTO otp_verification_data "
                "(user_id, email, otp_hashed, is_used, created_at, expire_at, purpose) "
                "VALUES (:user_id, :email, :otp, NULL, :created, :expires, :purpose)"
            ),
            {
                "user_id": "migration-user",
                "email": "migration@example.com",
                "otp": "hashed-otp",
                "created": "2026-01-01 00:00:00",
                "expires": "2026-01-01 00:10:00",
                "purpose": "email_verification",
            },
        )
        database.session.execute(
            text(
                "INSERT INTO token_rotation_data "
                "(user_id, token_hashed, is_revoked, expire_at, ip_address, user_agent) "
                "VALUES (:user_id, :token, NULL, :expires, :ip, :agent)"
            ),
            {
                "user_id": "migration-user",
                "token": "hashed-token",
                "expires": "2026-01-08 00:00:00",
                "ip": "127.0.0.1",
                "agent": "migration-test",
            },
        )
        database.session.commit()

        upgrade(directory="migrations")

        login = database.session.execute(
            text("SELECT logged_in_at FROM login_data WHERE user_id = :user_id"),
            {"user_id": "migration-user"},
        ).one()
        otp = database.session.execute(
            text("SELECT is_used, purpose FROM otp_verification_data WHERE user_id = :user_id"),
            {"user_id": "migration-user"},
        ).one()
        token = database.session.execute(
            text("SELECT is_revoked FROM token_rotation_data WHERE user_id = :user_id"),
            {"user_id": "migration-user"},
        ).one()
        columns = {
            column["name"]: column
            for column in inspect(database.engine).get_columns("otp_verification_data")
        }

    assert login.logged_in_at is not None
    assert not otp.is_used
    assert otp.purpose == "email_verification"
    assert not token.is_revoked
    assert columns["purpose"]["type"].length == 100
