from app.extensions.extensions import database, datetime, timedelta, timezone
from app.models.accounts import Account


class PasswordReset(database.Model):
    __tablename__ = "password_reset_data"

    id = database.Column(database.Integer, primary_key=True)

    user_id = database.Column(
        database.String(36),
        database.ForeignKey(Account.id, ondelete="CASCADE", onupdate="CASCADE"),
        index=True,
    )

    user = database.relationship("Account", back_populates="forgot_password")

    token = database.Column(database.String(500), nullable=False, unique=True, index=True)

    expires = database.Column(
        database.DateTime, default=lambda: datetime.now(timezone.utc) + timedelta(minutes=15), nullable=False
    )

    def __repr__(self):
        return f"<PasswordReset (id = {self.id}, user_id = {self.user_id}, token = {self.token}, expires = {self.expires})>"
