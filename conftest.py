import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models import User


@pytest.fixture
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def init_database(app):
    user = User(email="test@example.com", name="Test User")
    user.set_password("password123")
    with app.app_context():
        db.session.add(user)
        db.session.commit()
        yield db
