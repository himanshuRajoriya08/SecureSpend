import smtplib

import click
from flask import Flask
from limits.errors import StorageError
from redis.exceptions import RedisError
from sqlalchemy import func, inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions.extensions import database, limiter, mail
from app.models.accounts import Account


def register_commands(app: Flask) -> None:
    @app.cli.command("bootstrap-super-admin")
    @click.argument("email")
    def bootstrap_super_admin(email: str) -> None:
        normalized_email = email.strip().lower()
        if not normalized_email:
            raise click.BadParameter("Email must not be empty.")

        try:
            existing_super_admin = database.session.query(Account.id).filter_by(
                role="SUPER ADMIN"
            ).first()
            if existing_super_admin:
                raise click.ClickException(
                    "A SUPER ADMIN already exists; bootstrap was not performed."
                )

            matching_accounts = (
                database.session.query(Account)
                .filter(func.lower(Account.email) == normalized_email)
                .limit(2)
                .all()
            )
            if not matching_accounts:
                raise click.ClickException(
                    f"No account found for {normalized_email}."
                )
            if len(matching_accounts) > 1:
                raise click.ClickException(
                    "Multiple accounts match that email; bootstrap was not performed."
                )

            account = matching_accounts[0]
            if not account.is_email_verified:
                raise click.ClickException(
                    "The account's email must be verified before bootstrap."
                )

            account.role = "SUPER ADMIN"
            database.session.commit()
        except click.ClickException:
            database.session.rollback()
            raise
        except SQLAlchemyError as exc:
            database.session.rollback()
            raise click.ClickException(
                f"Database operation failed ({type(exc).__name__})."
            ) from exc

        click.echo(f"{normalized_email} is now SUPER ADMIN.")

    @app.cli.command("check-services")
    def check_services() -> None:
        failures = []

        try:
            expected_tables = set(database.metadata.tables)
            existing_tables = set(inspect(database.engine).get_table_names())
            missing_tables = expected_tables - existing_tables
            if missing_tables:
                raise RuntimeError("Required database tables are missing")
            database.session.execute(text("SELECT 1"))
            click.echo("Database: ok")
        except (RuntimeError, SQLAlchemyError) as exc:
            click.echo(f"Database: failed ({type(exc).__name__})")
            failures.append("database")

        try:
            if not limiter.storage.check():
                raise RuntimeError("Storage health check returned false")
            click.echo("Rate-limit storage: ok")
        except (RedisError, StorageError, RuntimeError) as exc:
            click.echo(f"Rate-limit storage: failed ({type(exc).__name__})")
            failures.append("rate-limit storage")

        try:
            with mail.connect() as connection:
                if connection.host is None:
                    raise RuntimeError("SMTP sending is suppressed")
                response, _ = connection.host.noop()
                if response != 250:
                    raise RuntimeError("SMTP server rejected the health check")
            click.echo("SMTP: ok")
        except (OSError, RuntimeError, smtplib.SMTPException) as exc:
            click.echo(f"SMTP: failed ({type(exc).__name__})")
            failures.append("SMTP")

        if failures:
            raise click.ClickException(
                "Unhealthy dependencies: " + ", ".join(failures)
            )
