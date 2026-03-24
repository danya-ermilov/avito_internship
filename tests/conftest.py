import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['JWT_SECRET'] = 'test-secret'
os.environ['TESTING'] = '1'

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import User, UserRole
from app.core.config import get_settings

TEST_ENGINE = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autocommit=False, autoflush=False, expire_on_commit=False)


@pytest.fixture(scope='session', autouse=True)
def setup_db():
    Base.metadata.create_all(bind=TEST_ENGINE)
    db = TestingSessionLocal()
    settings = get_settings()
    db.add_all([
        User(id=settings.admin_fixed_user_id, email='admin@example.com', role=UserRole.admin),
        User(id=settings.user_fixed_user_id, email='user@example.com', role=UserRole.user),
    ])
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture()
def client():
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_token(client):
    res = client.post('/dummyLogin', json={'role': 'admin'})
    assert res.status_code == 200
    return res.json()['token']


@pytest.fixture()
def user_token(client):
    res = client.post('/dummyLogin', json={'role': 'user'})
    assert res.status_code == 200
    return res.json()['token']
