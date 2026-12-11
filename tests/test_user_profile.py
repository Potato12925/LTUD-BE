from datetime import timedelta

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.services.email_service import EmailService


@pytest.fixture
def profile_client(tmp_path, monkeypatch):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'profile.db').as_posix()}",
        "SECRET_KEY": "s" * 40,
        "JWT_SECRET_KEY": "j" * 40,
        "OTP_HMAC_KEY": "o" * 40,
        "OTP_RESEND_COOLDOWN_SECONDS": 60,
    }, log_startup=False)
    with app.app_context():
        db.create_all()

    delivered = []
    monkeypatch.setattr(
        EmailService,
        "send_registration_otp",
        lambda email, otp, ttl: delivered.append((email, otp)),
    )
    monkeypatch.setattr(EmailService, "send_password_reset_otp", lambda *args: None)
    monkeypatch.setattr(EmailService, "send_password_changed_notice", lambda *args: None)

    with app.test_client() as client:
        yield client, delivered, app

    with app.app_context():
        db.drop_all()


def _register_and_login(client, delivered, email, full_name="Nguyen Van A", university="PTIT", major="IT"):
    register = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "a sufficiently long password",
            "university": university,
            "major": major,
        },
    )
    assert register.status_code == 202, register.json
    challenge_id = register.json["data"]["challenge_id"]
    otp = delivered[-1][1]

    verified = client.post(
        "/api/v1/auth/register/verify",
        json={"challenge_id": challenge_id, "otp": otp},
    )
    assert verified.status_code == 201, verified.json

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "a sufficiently long password"},
    )
    assert login.status_code == 200, login.json
    return login.json["data"]


def test_get_and_put_users_me_success_and_persistence(profile_client):
    client, delivered, _app = profile_client
    auth_data = _register_and_login(client, delivered, "student@example.com")
    headers = {"Authorization": f"Bearer {auth_data['access_token']}"}
    user_id = auth_data["user"]["id"]

    fetched = client.get("/api/v1/users/me", headers=headers)
    assert fetched.status_code == 200
    assert fetched.headers.get("Cache-Control") == "no-store"
    assert set(fetched.json) == {"success", "code", "message", "data", "errors", "meta"}
    assert fetched.json["success"] is True
    assert fetched.json["code"] == "SUCCESS"
    assert fetched.json["data"]["id"] == user_id
    assert fetched.json["data"]["email"] == "student@example.com"
    assert fetched.json["data"]["full_name"] == "Nguyen Van A"
    assert fetched.json["data"]["university"] == "PTIT"
    assert fetched.json["data"]["major"] == "IT"
    assert fetched.json["data"]["avatar_url"] is None
    assert "password_hash" not in fetched.json["data"]
    assert "auth_version" not in fetched.json["data"]

    updated = client.put(
        "/api/v1/users/me",
        headers=headers,
        json={
            "full_name": "  Nguyễn Văn B  ",
            "university": "  Đại học Bách Khoa  ",
            "major": "  Khoa học máy tính  ",
            "avatar_url": "  https://cdn.example.com/avatars/u1.png  ",
        },
    )
    assert updated.status_code == 200
    assert updated.headers.get("Cache-Control") == "no-store"
    assert updated.json["code"] == "SUCCESS"
    assert updated.json["data"]["full_name"] == "Nguyễn Văn B"
    assert updated.json["data"]["university"] == "Đại học Bách Khoa"
    assert updated.json["data"]["major"] == "Khoa học máy tính"
    assert updated.json["data"]["avatar_url"] == "https://cdn.example.com/avatars/u1.png"

    # Partial update preserves untouched avatar_url and clears blank university/major to None.
    partial = client.put(
        "/api/v1/users/me",
        headers=headers,
        json={"university": "   ", "major": None},
    )
    assert partial.status_code == 200
    assert partial.json["data"]["full_name"] == "Nguyễn Văn B"
    assert partial.json["data"]["avatar_url"] == "https://cdn.example.com/avatars/u1.png"
    assert partial.json["data"]["university"] is None
    assert partial.json["data"]["major"] is None

    # Clear avatar_url explicitly with null; confirm persistence across GET /users/me and GET /auth/me.
    cleared = client.put("/api/v1/users/me", headers=headers, json={"avatar_url": None})
    assert cleared.status_code == 200
    assert cleared.json["data"]["avatar_url"] is None

    re_fetched = client.get("/api/v1/users/me", headers=headers)
    assert re_fetched.status_code == 200
    assert re_fetched.json["data"] == cleared.json["data"]

    auth_me = client.get("/api/v1/auth/me", headers=headers)
    assert auth_me.status_code == 200
    assert auth_me.json["data"]["user"] == cleared.json["data"]


def test_users_me_authentication_and_cross_user_isolation(profile_client):
    client, delivered, app = profile_client

    assert client.get("/api/v1/users/me").status_code == 401
    assert client.put("/api/v1/users/me", json={"full_name": "No Auth"}).status_code == 401
    assert client.get("/api/v1/users/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401

    user_a = _register_and_login(client, delivered, "usera@example.com", full_name="User A")
    user_b = _register_and_login(client, delivered, "userb@example.com", full_name="User B")

    access_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    refresh_a = {"Authorization": f"Bearer {user_a['refresh_token']}"}
    access_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    # Refresh tokens must not be accepted on access-protected /users/me routes.
    assert client.get("/api/v1/users/me", headers=refresh_a).status_code == 401
    assert client.put("/api/v1/users/me", headers=refresh_a, json={"full_name": "Bad"}).status_code == 401

    # Expired access token returns 401 TOKEN_EXPIRED.
    with app.app_context():
        expired = create_access_token(
            identity=user_a["user"]["id"],
            additional_claims={"sid": "missing", "av": 0},
            expires_delta=timedelta(seconds=-1),
        )
    expired_res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired}"})
    assert expired_res.status_code == 401
    assert expired_res.json["code"] == "TOKEN_EXPIRED"

    # Updating user A does not affect user B.
    assert client.put("/api/v1/users/me", headers=access_a, json={"full_name": "User A Updated"}).status_code == 200
    fetched_b = client.get("/api/v1/users/me", headers=access_b)
    assert fetched_b.status_code == 200
    assert fetched_b.json["data"]["full_name"] == "User B"

    # Logout revokes session for both GET and PUT /users/me.
    assert client.post("/api/v1/auth/logout", headers=access_a).status_code == 200
    revoked_get = client.get("/api/v1/users/me", headers=access_a)
    revoked_put = client.put("/api/v1/users/me", headers=access_a, json={"full_name": "After Logout"})
    assert revoked_get.status_code == 401
    assert revoked_get.json["code"] == "TOKEN_REVOKED"
    assert revoked_put.status_code == 401
    assert revoked_put.json["code"] == "TOKEN_REVOKED"


def test_put_users_me_validation_and_bad_requests(profile_client):
    client, delivered, _app = profile_client
    auth_data = _register_and_login(client, delivered, "val@example.com")
    headers = {"Authorization": f"Bearer {auth_data['access_token']}"}

    non_json = client.put("/api/v1/users/me", headers=headers, data="plain text", content_type="text/plain")
    assert non_json.status_code == 400
    assert non_json.json["code"] == "INVALID_REQUEST"

    non_object = client.put("/api/v1/users/me", headers=headers, json=["not", "an", "object"])
    assert non_object.status_code == 400
    assert non_object.json["code"] == "INVALID_REQUEST"

    invalid_payloads = [
        {},
        {"full_name": "   "},
        {"full_name": None},
        {"full_name": "x" * 256},
        {"university": "u" * 256},
        {"major": "m" * 256},
        {"avatar_url": "javascript:alert(1)"},
        {"avatar_url": "ftp://example.com/a.png"},
        {"avatar_url": "https://example.com/has space.png"},
        {"email": "hijack@example.com"},
        {"id": "other-id"},
        {"auth_provider": "GUEST"},
        {"created_at": 1},
    ]
    for payload in invalid_payloads:
        resp = client.put("/api/v1/users/me", headers=headers, json=payload)
        assert resp.status_code == 422, f"Expected 422 for {payload}, got {resp.status_code}: {resp.json}"
        assert set(resp.json) == {"success", "code", "message", "data", "errors", "meta"}
        assert resp.json["success"] is False
        assert resp.json["code"] == "VALIDATION_ERROR"
        assert resp.json["data"] is None
        assert isinstance(resp.json["errors"], dict)


def test_users_me_swagger_spec(profile_client):
    client, _delivered, _app = profile_client
    spec = client.get("/apispec_1.json")
    assert spec.status_code == 200
    assert "/api/v1/users/me" in spec.json["paths"]
    path_item = spec.json["paths"]["/api/v1/users/me"]
    assert "get" in path_item
    assert "put" in path_item
    assert path_item["get"]["security"] == [{"Bearer": []}]
    assert path_item["put"]["security"] == [{"Bearer": []}]
