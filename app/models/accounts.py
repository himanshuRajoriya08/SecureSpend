from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions.extensions import database, datetime, timezone
import uuid


class Account(database.Model):
    __tablename__ = "account_data"

    id = database.Column(database.String(36), primary_key=True, default=lambda: uuid.uuid4().hex)

    user_name = database.Column(database.String(50), nullable=False)

    email = database.Column(database.String(120), unique=True, nullable=False, index=True)

    role = database.Column(
        database.Enum("USER", "ADMIN", "SUPER ADMIN", name="roles"),
        default="USER",
        nullable=False,
    )

    is_email_verified = database.Column(database.Boolean, default=False, nullable=False)

    password = database.Column(database.String(255), nullable=False)

    date = database.Column(database.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    otp_verify = database.relationship(
        "OtpVerification", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    login_sessions = database.relationship(
        "Login", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    expenses = database.relationship(
        "Expenses", back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    forgot_password = database.relationship(
        "PasswordReset",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    token_rotation = database.relationship(
        "TokenRotation",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def verify_password(self, password):
        return check_password_hash(self.password, password)

    def __repr__(self):
        return f"<Account (id = {self.id}, user_name = {self.user_name}, email = {self.email}, role = {self.role}, is_email_verified = {self.is_email_verified}, date = {self.date})>"
