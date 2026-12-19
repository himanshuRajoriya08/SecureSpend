"""Production Factory for Expenses model."""
import factory
from factory.alchemy import SQLAlchemyModelFactory
from app.models.expenses import Expenses
from app import database as db
from .account_factory import AccountFactory
from faker import Faker
from datetime import datetime

fake = Faker()


class ExpensesFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Expenses
        sqlalchemy_session = db.session

    # Expenses.id is Integer PK in your model
    id = factory.Faker('pyint', min_value=1, max_value=10_000_000)
    title = factory.Faker('sentence', nb_words=3)
    earning = factory.Faker('pyint', min_value=0, max_value=10000)
    spending = factory.Faker('pyint', min_value=0, max_value=5000)
    description = factory.Faker('text', max_nb_chars=200)
    date = factory.LazyFunction(datetime.now)

    # Expenses.user_id is String FK referencing Account.id
    user_id = factory.LazyAttribute(lambda o: o._account_id)

    @factory.post_generation
    def _link_account(self, create, extracted, **kwargs):
        # Ensure we create a matching Account and set user_id to Account.id (String)
        if extracted is None:
            account = AccountFactory()
            if create:
                db.session.add(account)
                db.session.flush()
            self.user_id = account.id

