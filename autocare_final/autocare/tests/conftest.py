import pytest

from app import create_app
from app.extensions import db
from config import TestConfig

VIN = "WBA8E9C50GK123456"


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_user(client, email="a@test.com"):
    client.post("/api/auth/register", json={"name": "Test", "email": email, "password": "password123"})
    token = client.post("/api/auth/login", json={"email": email, "password": "password123"}).json["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def auth(client):
    return make_user(client)


@pytest.fixture()
def vehicle(client, auth):
    r = client.post("/api/vehicles", headers=auth, json={
        "vin": VIN, "registration_number": "MH01AB1234", "make": "BMW",
        "model": "320d", "year": 2020, "mileage": 30000})
    assert r.status_code == 201
    return r.json
