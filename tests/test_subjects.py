import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.models.auth import AuthSession
from app.models.user import User
from app.services.auth_service import now_ms


@pytest.fixture()
def client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-secret",
            "JWT_SECRET_KEY": "test-jwt-secret-key-at-least-32-bytes",
            "OTP_HMAC_KEY": "test-otp-key",
        },
        log_startup=False,
    )
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _create_user_headers(app, user_id: str, email: str):
    with app.app_context():
        ts = now_ms()
        user = User(
            id=user_id,
            full_name=f"User {user_id}",
            email=email,
            auth_provider="EMAIL",
            email_verified_at=ts,
            auth_version=1,
            created_at=ts,
        )
        session = AuthSession(
            id=f"sess-{user_id}",
            user_id=user.id,
            refresh_jti=f"jti-{user_id}",
            auth_version=1,
            expires_at=ts + 600_000,
        )
        db.session.add_all([user, session])
        db.session.commit()
        token = create_access_token(
            identity=user.id,
            additional_claims={"sid": session.id, "av": 1},
        )
        return {"Authorization": f"Bearer {token}"}


def test_subjects_endpoints_require_jwt(client):
    assert client.get("/api/v1/subjects").status_code == 401
    assert client.post("/api/v1/subjects", json={"name": "DSA"}).status_code == 401
    assert client.get("/api/v1/subjects/1").status_code == 401
    assert client.patch("/api/v1/subjects/1", json={"name": "DSA"}).status_code == 401
    assert client.delete("/api/v1/subjects/1").status_code == 401


def test_subject_crud_lifecycle_and_search(client):
    headers = _create_user_headers(client.application, "u-1", "u1@example.com")

    # Create subject 1 (minimal)
    create_1 = client.post("/api/v1/subjects", headers=headers, json={"name": "  Machine Learning  "})
    assert create_1.status_code == 201
    body_1 = create_1.get_json()
    assert set(body_1.keys()) == {"success", "code", "message", "data", "errors", "meta"}
    assert body_1["code"] == "CREATED"
    s1 = body_1["data"]
    assert s1["name"] == "Machine Learning"
    assert s1["color_hex"] == "#4F46E5"
    assert s1["coverage_percent"] == 0
    assert s1["user_id"] == "u-1"

    # Create subject 2 (full)
    create_2 = client.post(
        "/api/v1/subjects",
        headers=headers,
        json={
            "name": "Database Systems",
            "code": "CS201",
            "description": "Relational algebra and SQL",
            "color_hex": "#10b981",
        },
    )
    assert create_2.status_code == 201
    s2 = create_2.get_json()["data"]
    assert s2["code"] == "CS201"
    assert s2["color_hex"] == "#10B981"

    # List & pagination & search
    list_all = client.get("/api/v1/subjects?page=1&limit=10", headers=headers)
    assert list_all.status_code == 200
    assert list_all.get_json()["meta"]["pagination"]["total_items"] == 2

    search_res = client.get("/api/v1/subjects?search=cs201", headers=headers)
    assert search_res.status_code == 200
    items = search_res.get_json()["data"]
    assert len(items) == 1
    assert items[0]["id"] == s2["id"]

    # Get single
    get_res = client.get(f"/api/v1/subjects/{s1['id']}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.get_json()["data"]["name"] == "Machine Learning"

    # Update
    patch_res = client.patch(
        f"/api/v1/subjects/{s1['id']}",
        headers=headers,
        json={"name": "Deep Learning", "code": "CS401", "color_hex": "#ef4444"},
    )
    assert patch_res.status_code == 200
    updated = patch_res.get_json()["data"]
    assert updated["name"] == "Deep Learning"
    assert updated["code"] == "CS401"
    assert updated["color_hex"] == "#EF4444"
    assert updated["updated_at"] >= s1["updated_at"]

    # Delete
    del_res = client.delete(f"/api/v1/subjects/{s1['id']}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.get_json()["data"] is None

    # Subsequent get -> 404
    missing_res = client.get(f"/api/v1/subjects/{s1['id']}", headers=headers)
    assert missing_res.status_code == 404
    assert missing_res.get_json()["code"] == "SUBJECT_NOT_FOUND"


def test_subject_validation_rejects_invalid_and_server_fields(client):
    headers = _create_user_headers(client.application, "u-val", "uval@example.com")

    assert client.post("/api/v1/subjects", headers=headers, json={"name": "   "}).status_code == 422
    assert client.post("/api/v1/subjects", headers=headers, json={"name": "Math", "color_hex": "red"}).status_code == 422
    assert client.post("/api/v1/subjects", headers=headers, json={"name": "Math", "coverage_percent": 99}).status_code == 422
    assert client.post("/api/v1/subjects", headers=headers, json={"name": "Math", "user_id": "other"}).status_code == 422

    created = client.post("/api/v1/subjects", headers=headers, json={"name": "Math"}).get_json()["data"]
    assert client.patch(f"/api/v1/subjects/{created['id']}", headers=headers, json={}).status_code == 422


def test_subject_ownership_isolation(client):
    headers_a = _create_user_headers(client.application, "user-a", "a@example.com")
    headers_b = _create_user_headers(client.application, "user-b", "b@example.com")

    subject_a = client.post("/api/v1/subjects", headers=headers_a, json={"name": "Algorithms"}).get_json()["data"]

    # User B cannot see A's subject in list
    list_b = client.get("/api/v1/subjects", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.get_json()["data"] == []

    # User B gets 403 FORBIDDEN on get/patch/delete
    assert client.get(f"/api/v1/subjects/{subject_a['id']}", headers=headers_b).status_code == 403
    assert client.patch(f"/api/v1/subjects/{subject_a['id']}", headers=headers_b, json={"name": "Hacked"}).status_code == 403
    assert client.delete(f"/api/v1/subjects/{subject_a['id']}", headers=headers_b).status_code == 403
