"""Production Factory for Account model - Dynamic + Unique data."""

import factory
from factory.alchemy import SQLAlchemyModelFactory
from faker import Faker
from app.models.accounts import Account
from app import database as db

fake = Faker()

class AccountFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Account
        sqlalchemy_session = db.session  # Auto-session injection
    
    id = factory.Faker('uuid4')
    user_name = factory.Faker('name')
    email = factory.Faker("email")
    role = factory.Iterator(['USER', 'ADMIN'])
    is_email_verified = True
    
    @factory.post_generation
    def set_password(self, create, extracted, **kwargs):
        """Auto-set hashed password."""
        if extracted:
            self.set_password(extracted)
        else:
            self.set_password('testpass123')  # Default secure pass
