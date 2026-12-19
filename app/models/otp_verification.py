from app.extensions.extensions import database, datetime, timedelta, timezone
from app.models.accounts import Account


class OtpVerification(database.Model):
    __tablename__ = "otp_verification_data"

    id = database.Column(database.Integer, primary_key=True)

    user_id = database.Column(database.String(36), database.ForeignKey(Account.id, ondelete="CASCADE", onupdate="CASCADE"), nullable=False, index=True)

    email = database.Column(database.String(200), nullable=False, index=True)

    otp_hashed = database.Column(database.String(500), nullable=False)

    is_used = database.Column(database.Boolean, default=False, nullable=False)

    created_at = database.Column(database.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    expire_at = database.Column(database.DateTime, default=lambda: datetime.now(timezone.utc) + timedelta(minutes=10), nullable=False)

    purpose = database.Column(database.String(100), nullable=False)

    user = database.relationship("Account", back_populates="otp_verify")

    def __repr__(self):
        return f"<OtpVerification (id = {self.id}, email = {self.email}, otp_hashed = {self.otp_hashed}, is_used = {self.is_used}, created_at = {self.created_at}, expire_at = {self.expire_at}, purpose = {self.purpose})>"
