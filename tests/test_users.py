import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def client(tmp_path):
    database_path = tmp_path / "users.sqlite"
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_path.as_posix()}",
    })
    with app.app_context():
        db.create_all()
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.drop_all()


def test_user_crud(client):
    created = client.post("/api/v1/users", json={"id": "u-1", "full_name": "A User"})
    assert created.status_code == 201
    assert set(created.json) == {"success", "code", "message", "data", "errors", "meta"}
    assert created.json["data"]["auth_provider"] == "GUEST"

    fetched = client.get("/api/v1/users/u-1")
    assert fetched.status_code == 200
    assert fetched.json["data"]["full_name"] == "A User"

    updated = client.patch("/api/v1/users/u-1", json={"major": "Computer Science"})
    assert updated.status_code == 200
    assert updated.json["data"]["major"] == "Computer Science"

    deleted = client.delete("/api/v1/users/u-1")
    assert deleted.status_code == 200
    assert client.get("/api/v1/users/u-1").status_code == 404


def test_user_validation_and_email_registration_bypass(client):
    invalid = client.post("/api/v1/users", json={"id": "u-1"})
    assert invalid.status_code == 422
    assert invalid.json["code"] == "VALIDATION_ERROR"

    client.post("/api/v1/users", json={"id": "u-1", "full_name": "First", "email": "a@example.com"})
    assert client.post("/api/v1/users", json={"id": "u-2", "full_name": "Second", "email": "a@example.com"}).status_code == 422
    assert client.post("/api/v1/users", json={"id": "u-3", "full_name": "Third", "auth_provider": "EMAIL"}).status_code == 422
