# tests/conftest.py
import os
import pytest

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URI"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-only-jwt-secret-key-with-at-least-32-bytes"
os.environ["SECRET_KEY"] = "test-only-flask-secret-key-with-at-least-32-bytes"
os.environ["RATELIMIT_STORAGE_URL"] = "memory://"

from app import createApp, database as db


@pytest.fixture(scope="function")
def app():
    test_app = createApp()
    with test_app.app_context():
        db.create_all()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope="function")
def client(app):
    return app.test_client()


@pytest.fixture(scope="function")
def db_session(app):
    with app.app_context():
        connection = db.engine.connect()
        transaction = connection.begin()
        db.session.configure(bind=connection)
        yield db.session
        db.session.rollback()
        transaction.rollback()
        connection.close()
        db.session.remove()
