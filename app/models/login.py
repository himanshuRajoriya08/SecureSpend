from app.extensions.extensions import database, datetime, timezone

from .accounts import Account


class Login(database.Model):
    __tablename__ = "login_data"

    id = database.Column(database.Integer, primary_key=True)

    user_id = database.Column(
        database.String(36),
        database.ForeignKey(Account.id, ondelete="CASCADE", onupdate="CASCADE"),
        index=True,
    )

    is_login = database.Column(database.Boolean, nullable=False)

    logged_in_at = database.Column(database.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = database.relationship("Account", back_populates="login_sessions")

    def __repr__(self):
        return f"<Login (id = {self.id}, user_id = {self.user_id}, is_login = {self.is_login})>"
