from app.extensions.extensions import database, datetime, timedelta, timezone
from app.models.accounts import Account


class TokenRotation(database.Model):
    __tablename__ = "token_rotation_data"

    id = database.Column(database.Integer, primary_key=True)

    user_id = database.Column(database.String(36), database.ForeignKey(Account.id, ondelete="CASCADE", onupdate="CASCADE"), index=True)

    user = database.relationship("Account", back_populates="token_rotation")

    token_hashed = database.Column(database.String(500), nullable=False)

    is_revoked = database.Column(database.Boolean, default=False, nullable=False)

    expire_at = database.Column(database.DateTime, default=lambda: datetime.now(timezone.utc) + timedelta(seconds=7), nullable=False)

    ip_address = database.Column(database.String(200), nullable=False)

    user_agent = database.Column(database.String(200), nullable=False)

    def __repr__(self):
        return f"<TokenRotation (id = {self.id}, user_id = {self.user_id}, token_hashed = {self.token_hashed}, is_revoked = {self.is_revoked}, expire_at = {self.expire_at}, ip_address = {self.ip_address}, user_agent = {self.user_agent})>"
