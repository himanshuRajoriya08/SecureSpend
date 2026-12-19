import logging
from app.extensions.extensions import database, datetime, timezone
from app.models.login import Login
from app.models.accounts import Account, generate_password_hash, check_password_hash
from app.models.token_rotation import TokenRotation
from app.models.password_reset import PasswordReset
from app.models.otp_verification import OtpVerification

logger = logging.getLogger(__name__)


class AuthRepository:

    @staticmethod
    def find_by_email(email):
        return OtpVerification.query.filter_by(email=email).order_by(OtpVerification.created_at.desc()).first()

    @staticmethod
    def find_by_user_id(user_id):
        user = Login.query.filter_by(user_id=user_id, is_login=True).first()
        if user:
            return user
        else:
            return None


    @staticmethod
    def find_password_reset_by_user_id(user_id):
        return PasswordReset.query.filter_by(user_id=user_id).first()

    @staticmethod
    def find_token(hashed_token):
        return PasswordReset.query.filter(
            PasswordReset.token == hashed_token,
            PasswordReset.expires > datetime.now(timezone.utc).replace(tzinfo=None),
        ).first()

    @staticmethod
    def get_all_data():
        return database.session.query(
            Account.id, Account.user_name, Account.email, Login.is_login
        ).outerjoin(Login, Account.id == Login.user_id).all()

    @staticmethod
    def find_token_rotation_by_user_id(user_id, refresh_token_cookie):
        if not refresh_token_cookie:
            return None

        candidates = TokenRotation.query.filter(
            TokenRotation.user_id == user_id,
            TokenRotation.is_revoked == False,
            TokenRotation.expire_at > datetime.now(timezone.utc).replace(tzinfo=None),
        ).with_for_update().all()
        for token_row in candidates:
            if check_password_hash(token_row.token_hashed, refresh_token_cookie):
                return token_row
        return None

    @staticmethod
    def revoke_user_sessions(user_id):
        try:
            database.session.query(TokenRotation).filter_by(
                user_id=user_id,
                is_revoked=False,
            ).update(
                {TokenRotation.is_revoked: True},
                synchronize_session=False,
            )
            database.session.query(Login).filter_by(user_id=user_id).delete(
                synchronize_session=False
            )
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to revoke sessions for user")
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def rotate_token_rotation(previous_token, replacement_token):
        try:
            previous_token.is_revoked = True
            database.session.add(replacement_token)
            database.session.commit()
            return True, None
        except Exception:
            logger.exception("Failed to rotate refresh token")
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def delete_expired_token():
        try:
            deleted_count = database.session.query(TokenRotation).filter(
                TokenRotation.expire_at < datetime.now(timezone.utc)
            ).delete(synchronize_session=False)
            database.session.commit()
            return deleted_count, None
        except Exception as e:
            logger.exception("Failed to delete expired tokens: %s", str(e))
            database.session.rollback()
            return None, "Database operation failed"

    @staticmethod
    def delete_revoked_token():
        try:
            deleted_count = TokenRotation.query.filter(
                TokenRotation.is_revoked == True
            ).delete(synchronize_session=False)
            database.session.commit()
            return deleted_count, None
        except Exception as e:
            logger.exception("Failed to delete revoked tokens: %s", str(e))
            database.session.rollback()
            return None, "Database operation failed"

    @staticmethod
    def delete_expired_used_otp():
        try:
            deleted_count = OtpVerification.query.filter(
                (OtpVerification.expire_at < datetime.now(timezone.utc)) | (OtpVerification.is_used == True)
            ).delete(synchronize_session=False)
            database.session.commit()
            return deleted_count, None
        except Exception as e:
            logger.exception("Failed to delete expired/used OTP: %s", str(e))
            database.session.rollback()
            return None, "Database operation failed"

    @staticmethod
    def save(data):
        try:
            database.session.add(data)
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to save: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def delete_by_user_id(user_id):
        try:
            database.session.query(Login).filter_by(user_id=user_id).delete()
            database.session.commit()
            return True, None
        except Exception as e:
            logger.exception("Failed to delete login by user_id: %s", str(e))
            database.session.rollback()
            return False, "Database operation failed"

    @staticmethod
    def delete_by_email(email):
        if not email:
            return None, "Email required", 400
        try:
            data = database.session.query(OtpVerification).filter_by(email=email)
            deleted = data.delete(synchronize_session='fetch')
            database.session.commit()
            if deleted:
                return deleted, None, 200
            return 0, "No record found", 404
        except Exception as e:
            logger.exception("Failed to delete OTP by email: %s", str(e))
            database.session.rollback()
            return None, "Database operation failed", 500
