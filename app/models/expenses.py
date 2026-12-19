from decimal import Decimal
from app.extensions.extensions import database, datetime, timezone

from .accounts import Account


class Expenses(database.Model):
    __tablename__ = "expenses_data"

    id = database.Column(database.Integer, primary_key=True)

    user_id = database.Column(
        database.String(36),
        database.ForeignKey(Account.id, ondelete="CASCADE", onupdate="CASCADE"),
        index=True,
    )

    user = database.relationship("Account", back_populates="expenses")

    title = database.Column(database.String(200), nullable=False)

    earning = database.Column(database.Numeric(12, 2), nullable=True)

    spending = database.Column(database.Numeric(12, 2), nullable=True)

    description = database.Column(database.String(500), nullable=False)

    date = database.Column(database.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<Expenses (id = {self.id}, title = {self.title}, earning = {self.earning}, spending = {self.spending}, description = {self.description}, date = {self.date})>"
