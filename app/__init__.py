from flask import Flask, jsonify, Blueprint, request
import os
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from limits.errors import StorageError
from redis.exceptions import RedisError
from app.config.configuration import config_map
from app.config.validation import validate_config
from app.commands import register_commands
from app.extensions.extensions import database, jwt, limiter, mail, migrate
from app.errors.error_handling import register_errors


def createApp():
    app = Flask(__name__)

    env = os.getenv("APP_ENV", "development")
    config_class = config_map.get(env)

    if config_class is None:
        raise RuntimeError(f"Invalid APP_ENV: {env}")

    app.config.from_object(config_class)
    app.config["APP_ENV"] = env
    app.config["REQUIRED_CONFIGS"] = getattr(config_class, "REQUIRED_CONFIGS", [])
    app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER")

    validate_config(app)

    database.init_app(app)
    migrate.init_app(app, database)
    limiter.init_app(app)
    mail.init_app(app)
    jwt.init_app(app)

    @jwt.unauthorized_loader
    def unauthorized_callback(_reason):
        return jsonify({"success": False, "error": "Unauthorized", "message": "Authentication required"}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(_reason):
        return jsonify({"success": False, "error": "Unauthorized", "message": "Invalid or expired authentication"}), 401

    @jwt.token_verification_failed_loader
    def token_verification_failed_callback(_headers, _payload):
        return jsonify({"success": False, "error": "Unauthorized", "message": "Token verification failed"}), 401

    register_errors(app)

    from app.models.accounts import Account
    from app.models.expenses import Expenses
    from app.models.login import Login
    from app.models.password_reset import PasswordReset
    from app.models.token_rotation import TokenRotation
    from app.models.otp_verification import OtpVerification

    from app.routes.accounts_routes import account_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.expenses_routes import expenses_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(account_bp, url_prefix="/accounts")
    app.register_blueprint(expenses_bp, url_prefix="/expenses")
    register_commands(app)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/healthz")
    @limiter.exempt
    def healthcheck():
        try:
            if not limiter.storage.check():
                app.logger.error("Rate-limit storage health check failed")
                return jsonify({"status": "unhealthy"}), 503
            expected_tables = set(database.metadata.tables)
            existing_tables = set(inspect(database.engine).get_table_names())
            missing_tables = expected_tables - existing_tables
            if missing_tables:
                app.logger.error(
                    "Database schema is missing required tables: %s",
                    ", ".join(sorted(missing_tables)),
                )
                return jsonify({"status": "unhealthy"}), 503
            database.session.execute(text("SELECT 1"))
        except (SQLAlchemyError, RedisError, StorageError):
            app.logger.exception("Application dependency health check failed")
            return jsonify({"status": "unhealthy"}), 503
        return jsonify({"status": "ok"}), 200

    return app
