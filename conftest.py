import pytest
from app import create_app
from app.extensions import db
from app.config import TestingConfig
from app.models import User

@pytest.fixture
def app():
    """Testler için Flask uygulamasını geçici olarak ayağa kaldırır."""
    app = create_app(config_class=TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    """Sanal HTTP istekleri yapabilmek için test istemcisini döner."""
    return app.test_client()

@pytest.fixture
def init_database(app):
    """Testler başlamadan önce veritabanına varsayılan bir kullanıcı ekler."""
    user = User(email="test@example.com", name="Test User")
    user.set_password("password123")
    with app.app_context():
        db.session.add(user)
        db.session.commit()
        yield db