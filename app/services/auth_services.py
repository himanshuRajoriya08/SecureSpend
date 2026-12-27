import secrets
import logging

from flask_jwt_extended import create_access_token, create_refresh_token
from flask import current_app

from app.extensions.extensions import database

from app.extensions.extensions import datetime, timezone, timedelta, mail
from flask_mail import Message
from app.utils.common_utils import get_time, generate_Otp, hash_token, ROLE_LEVEL
from app.models.login import Login
from app.models.password_reset import PasswordReset
from app.models.accounts import Account, generate_password_hash, check_password_hash
from app.models.token_rotation import TokenRotation
from app.models.otp_verification import OtpVerification
from app.repositories.account_repositories import AccountRepository
from app.repositories.auth_repositories import AuthRepository
from app.validations.accounts_validation import AccountValidator
from app.validations.auth_validation import AuthValidator

logger = logging.getLogger(__name__)
DUMMY_PASSWORD_HASH = generate_password_hash("nonexistent-account-password")


class AuthServices:

    @staticmethod
    def verify_email(email):
        existing = AccountRepository.find_by_email(email)
        if existing and existing.is_email_verified:
            return None, None, 200

        otp = generate_Otp()
        otp_str = str(otp)
        otp_hashed = generate_password_hash(otp_str)

        account = existing
        if account is None:
            account = Account(
                user_name="pending",
                email=email,
                is_email_verified=False,
                password=generate_password_hash(secrets.token_urlsafe(16)),
            )
            saved, save_error = AccountRepository.save(account)
            if not saved:
                return None, save_error, 500

        otp_record = OtpVerification(
            user_id=account.id,
            email=email,
            otp_hashed=otp_hashed,
            is_used=False,
            purpose="email_verification",
            expire_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            created_at=datetime.now(timezone.utc),
        )
        saved, save_error = AuthRepository.save(otp_record)
        if not saved:
            return None, save_error, 500
        
        # print(f"OTP for {email}: {otp_str}")  # For debugging purposes, remove in production

        try:
            msg = Message(
                subject="OTP to verify your email",
                sender=current_app.config.get("MAIL_DEFAULT_SENDER"),
                recipients=[email],
            )
            msg.body = f'Your OTP to verify your email is {otp_str}'
            mail.send(msg)
        except Exception:
            # Delivery details must not reveal whether the address is registered.
            logger.exception("Failed to send verification email")

        return "If this address can be verified, instructions will be sent.", None, 200

    @staticmethod
    def create_account(data):
        email = data.get("email")
        existing = AccountRepository.find_by_email(email)
        if not existing:
            return None, "No pending account found. Request verification first.", 400
        if existing.is_email_verified:
            return None, "User already verified. Please login.", 409

        existing_otp = AuthRepository.find_by_email(email)
        if not existing_otp:
            return None, "No OTP found. Please request verification first.", 400

        otp_input = str(data.get("otp", ""))
        if existing_otp.purpose != "email_verification":
            return None, "Invalid or expired OTP", 409
        expire_at = existing_otp.expire_at
        if expire_at is not None and expire_at.tzinfo is not None:
            expire_at = expire_at.replace(tzinfo=None)
        is_expired = expire_at is None or expire_at < datetime.now(timezone.utc).replace(tzinfo=None)
        is_used = existing_otp.is_used
        if is_used or is_expired or not check_password_hash(existing_otp.otp_hashed, otp_input):
            return None, "Invalid or expired OTP", 409

        existing.user_name = data.get("user_name", existing.user_name)
        existing.date = get_time(data.get("date"))
        existing.set_password(data.get("password"))
        existing.is_email_verified = True
        existing_otp.is_used = True
        try:
            database.session.add_all([existing, existing_otp])
            database.session.commit()
        except Exception:
            logger.exception("Failed to complete account registration")
            database.session.rollback()
            return None, "Database operation failed", 500
        return "Account verified and updated", None, 200

    @staticmethod
    def login(data, ip_address, user_agent):
        account = AccountRepository.find_by_email(data.get("email"))
        password = data.get("password")
        if account is None:
            check_password_hash(DUMMY_PASSWORD_HASH, password)
        password_valid = account.verify_password(password) if account else False
        if not account or not account.is_email_verified or not password_valid:
            return None, "Invalid email or password", 401

        existing_login = AuthRepository.find_by_user_id(account.id)
        if existing_login:
            existing_login.is_login = True
            saved, save_error = AuthRepository.save(existing_login)
            if not saved:
                return None, save_error, 500

        else:
            login_session = Login(user_id=account.id, is_login=True)
            saved, save_error = AuthRepository.save(login_session)
            if not saved:
                return None, save_error, 500

        access_token = create_access_token(identity=account.id)
        refresh_token = create_refresh_token(identity=account.id)

        token_hashed = generate_password_hash(refresh_token)
        token_rotate = TokenRotation(
            user_id=account.id,
            token_hashed=token_hashed,
            is_revoked=False,
            expire_at=datetime.now(timezone.utc) + timedelta(days=7),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        saved, save_error = AuthRepository.save(token_rotate)
        if not saved:
            return None, save_error, 500

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
        }, None, 200

    @staticmethod
    def logout(user_id, cookie):
        existing = AuthRepository.find_by_user_id(user_id)
        if not existing:
            return None, "No active session", 400

        revoked, revoke_error = AuthRepository.revoke_user_sessions(user_id)
        if not revoked:
            return None, revoke_error, 500

        return "Logged out successfully", None, 200

    @staticmethod
    def refresh_token(user_id, ip_address, user_agent, refresh_token_cookie):
        login_session = AuthRepository.find_by_user_id(user_id)
        error = AuthValidator.validate_login_exists(login_session)
        if error:
            return None, error, 404

        account = AccountRepository.find_by_user_id(user_id)
        error = AccountValidator.validate_user_exists(account)
        if error:
            return None, error, 404

        exist_refresh = AuthRepository.find_token_rotation_by_user_id(user_id, refresh_token_cookie)
        error = AuthValidator.validate_token_rotation_exist(exist_refresh)
        if error:
            revoked, revoke_error = AuthRepository.revoke_user_sessions(user_id)
            if not revoked:
                return None, revoke_error, 500
            return None, error, 404

        access_token = create_access_token(identity=account.id)
        refresh_token = create_refresh_token(identity=account.id)

        token_hashed = generate_password_hash(refresh_token)
        token_rotate = TokenRotation(
            user_id=account.id,
            token_hashed=token_hashed,
            is_revoked=False,
            expire_at=datetime.now(timezone.utc) + timedelta(days=7),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        rotated, rotate_error = AuthRepository.rotate_token_rotation(exist_refresh, token_rotate)
        if not rotated:
            return None, rotate_error, 500

        return {"access_token": access_token, "refresh_token": refresh_token}, None, 200

    @staticmethod
    def deleting_expired_token():
        deleted_count, error_msg = AuthRepository.delete_expired_token()
        if error_msg:
            return None, error_msg, 500
        return f"{deleted_count} expired tokens deleted", None, 200

    @staticmethod
    def deleting_revoked_token():
        deleted_count, error_msg = AuthRepository.delete_revoked_token()
        if error_msg:
            return None, error_msg, 500
        return f"{deleted_count} revoked tokens deleted", None, 200

    @staticmethod
    def deleting_expired_used_otp():
        deleted_count, error_msg = AuthRepository.delete_expired_used_otp()
        if error_msg:
            return None, error_msg, 500
        return f"{deleted_count} OTP records deleted", None, 200

    @staticmethod
    def reset_password(token, password):
        hashed_token = hash_token(token)
        reset_entry = AuthRepository.find_token(hashed_token)
        error = AuthValidator.validate_reset_entry_exist(reset_entry)
        if error:
            return None, "Invalid or expired token", 400

        existing = AccountRepository.find_by_user_id(reset_entry.user_id)
        if not existing:
            return None, "User not found", 404

        try:
            existing.set_password(password)
            database.session.delete(reset_entry)
            database.session.query(Login).filter_by(user_id=existing.id).delete()
            database.session.query(TokenRotation).filter_by(
                user_id=existing.id,
                is_revoked=False,
            ).update(
                {TokenRotation.is_revoked: True},
                synchronize_session=False,
            )
            database.session.commit()
        except Exception:
            logger.exception("Failed to reset account password")
            database.session.rollback()
            return None, "Database operation failed", 500

        return "Password updated successfully", None, 200

    @staticmethod
    def checking_admin_and_promote(current_id, target_id):
        target_existing = AccountRepository.find_by_user_id(target_id)
        target_errors = AccountValidator.validate_user_exists(target_existing)
        if target_errors:
            return None, target_errors, 404

        current_existing = AccountRepository.find_by_user_id(current_id)
        current_errors = AccountValidator.validate_user_exists(current_existing)
        if current_errors:
            return None, current_errors, 404

        if current_existing.role != "SUPER ADMIN":
            return None, "Only SUPER ADMIN can promote users", 403

        if target_existing.role == "ADMIN":
            return "User is already ADMIN", None, 200

        if ROLE_LEVEL[target_existing.role] >= ROLE_LEVEL[current_existing.role]:
            return None, "You cannot promote this user", 401

        target_existing.role = "ADMIN"
        saved, error_msg = AccountRepository.save(target_existing)
        if error_msg:
            return None, error_msg, 500
        return "User promoted to ADMIN", None, 200

    @staticmethod
    def checking_admin_and_disparage(current_id, target_id):
        target_existing = AccountRepository.find_by_user_id(target_id)
        target_errors = AccountValidator.validate_user_exists(target_existing)
        if target_errors:
            return None, target_errors, 404

        current_existing = AccountRepository.find_by_user_id(current_id)
        current_errors = AccountValidator.validate_user_exists(current_existing)
        if current_errors:
            return None, current_errors, 404

        if current_existing.role != "SUPER ADMIN":
            return None, "Only SUPER ADMIN can disparage users", 403

        if ROLE_LEVEL[target_existing.role] >= ROLE_LEVEL[current_existing.role]:
            return None, "You cannot disparage this user", 401

        target_existing.role = "USER"
        saved, error_msg = AccountRepository.save(target_existing)
        if error_msg:
            return None, error_msg, 500
        return "User disparaged to USER", None, 200

    @staticmethod
    def checking_user_and_forgot_password(email):
        existing = AccountRepository.find_by_email(email)
        if not existing or not existing.is_email_verified:
            return None, None, 200

        token = secrets.token_urlsafe(32)
        hashed_token = hash_token(token)

        password_reset_existing = AuthRepository.find_password_reset_by_user_id(existing.id)
        if password_reset_existing:
            password_reset_existing.token = hashed_token
            password_reset_existing.expires = datetime.now(timezone.utc) + timedelta(minutes=15)
            saved, save_error = AuthRepository.save(password_reset_existing)
            if save_error:
                return None, save_error, 500
        else:
            reset = PasswordReset(
                user_id=existing.id,
                token=hashed_token,
                expires=datetime.now(timezone.utc) + timedelta(minutes=15),
            )
            saved, save_error = AuthRepository.save(reset)
            if save_error:
                return None, save_error, 500
        return token, None, 200

    @staticmethod
    def get_reset_token():
        return secrets.token_urlsafe(32)





class LoginServices:

    @staticmethod
    def get_login(user_id):
        login_session = AuthRepository.find_by_user_id(user_id)
        error = AuthValidator.validate_login_exists(login_session)
        if error:
            return None, error, 404

        account = AccountRepository.find_by_user_id(user_id)
        error = AccountValidator.validate_user_exists(account)
        if error:
            return None, error, 404

        return {
            "id": account.id,
            "user_name": account.user_name,
            "email": account.email,
            "is_logged_in": login_session.is_login,
        }, None, 200

    @staticmethod
    def get_all_login():
        all_sessions = AuthRepository.get_all_data()
        login_list = [{
            "id": row.id,
            "user_name": row.user_name,
            "email": row.email,
            "is_logged_in": row.is_login or False,
        } for row in all_sessions]
        return login_list, None, 200
