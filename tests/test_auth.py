import pytest
from datetime import timedelta
from flask_jwt_extended import create_access_token
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.auth import OtpChallenge
from app.services import auth_service
from app.services.email_service import EmailService, EmailDeliveryError


@pytest.fixture
def auth(tmp_path, monkeypatch):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'auth.db').as_posix()}",
                      "SECRET_KEY": "s" * 40, "JWT_SECRET_KEY": "j" * 40, "OTP_HMAC_KEY": "o" * 40,
                      "OTP_RESEND_COOLDOWN_SECONDS": 60})
    with app.app_context():
        db.create_all()
    delivered = []
    monkeypatch.setattr(EmailService, "send_registration_otp", lambda email, otp, ttl: delivered.append(("REGISTER", email, otp)))
    monkeypatch.setattr(EmailService, "send_password_reset_otp", lambda email, otp, ttl: delivered.append(("RESET", email, otp)))
    monkeypatch.setattr(EmailService, "send_password_changed_notice", lambda email: None)
    clock = [1_700_000_000_000]
    monkeypatch.setattr(auth_service, "now_ms", lambda: clock[0])
    with app.test_client() as client:
        yield client, delivered, clock, app
    with app.app_context():
        db.drop_all()


def register(client, delivered, email="A@Example.com"):
    response = client.post("/api/v1/auth/register", json={"full_name": "A User", "email": email,
                                                       "password": "a sufficiently long password"})
    assert response.status_code == 202, response.json
    return response.json["data"]["challenge_id"], delivered[-1][2]


def account(client, delivered):
    challenge, otp = register(client, delivered)
    response = client.post("/api/v1/auth/register/verify", json={"challenge_id": challenge, "otp": otp})
    assert response.status_code == 201, response.json
    return response.json["data"]["user"]


def login(client):
    response = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "a sufficiently long password"})
    assert response.status_code == 200, response.json
    return response.json["data"]


def test_registration_login_session_and_reset(auth):
    client, delivered, clock, app = auth
    challenge, otp = register(client, delivered)
    with app.app_context():
        assert User.query.count() == 0
        assert OtpChallenge.query.first().pending_password_hash != "a sufficiently long password"
    invalid = client.post("/api/v1/auth/register/verify", json={"challenge_id": challenge, "otp": "000000" if otp != "000000" else "111111"})
    assert invalid.json["code"] == "OTP_INVALID"
    created = client.post("/api/v1/auth/register/verify", json={"challenge_id": challenge, "otp": otp})
    assert created.status_code == 201
    user = created.json["data"]["user"]
    assert user["email"] == "a@example.com"
    assert set(user) == {"id", "full_name", "email", "avatar_url", "university", "major", "auth_provider", "created_at"}
    assert client.post("/api/v1/auth/register/verify", json={"challenge_id": challenge, "otp": otp}).json["code"] == "OTP_ALREADY_USED"
    assert client.post("/api/v1/auth/register", json={"full_name": "A", "email": "a@EXAMPLE.COM", "password": "a sufficiently long password"}).json["code"] == "EMAIL_ALREADY_EXISTS"
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrong"}).json["code"] == "INVALID_CREDENTIALS"
    tokens = login(client)
    access = {"Authorization": "Bearer " + tokens["access_token"]}
    refresh = {"Authorization": "Bearer " + tokens["refresh_token"]}
    assert client.get(f"/api/v1/users/{user['id']}").status_code == 401
    assert client.get(f"/api/v1/users/{user['id']}", headers=access).status_code == 200
    assert client.patch(f"/api/v1/users/{user['id']}", json={"email": "hijack@example.com"}, headers=access).status_code == 422
    other_challenge, other_otp = register(client, delivered, "other@example.com")
    other_user = client.post("/api/v1/auth/register/verify", json={"challenge_id": other_challenge, "otp": other_otp})
    assert other_user.status_code == 201
    other_login = client.post("/api/v1/auth/login", json={"email": "other@example.com", "password": "a sufficiently long password"})
    other_access = {"Authorization": "Bearer " + other_login.json["data"]["access_token"]}
    assert client.get(f"/api/v1/users/{user['id']}", headers=other_access).status_code == 403
    assert client.delete(f"/api/v1/users/{user['id']}", headers=other_access).status_code == 403
    assert client.post("/api/v1/auth/logout", headers=other_access).json["code"] == "LOGOUT_SUCCESS"
    assert client.get("/api/v1/auth/me", headers=other_access).json["code"] == "TOKEN_REVOKED"
    assert client.get("/api/v1/auth/me", headers=access).json["data"]["user"]["id"] == user["id"]
    assert client.get("/api/v1/auth/me", headers=refresh).status_code == 401
    assert client.post("/api/v1/auth/refresh", headers=access).status_code == 401
    rotated = client.post("/api/v1/auth/refresh", headers=refresh)
    assert rotated.status_code == 200
    assert client.post("/api/v1/auth/refresh", headers=refresh).json["code"] == "TOKEN_REVOKED"
    assert client.get("/api/v1/auth/me", headers=access).json["code"] == "TOKEN_REVOKED"
    tokens = login(client)
    access = {"Authorization": "Bearer " + tokens["access_token"]}
    forgot = client.post("/api/v1/auth/password/forgot", json={"email": "A@Example.com"})
    first_recovery_otp = delivered[-1][2]
    clock[0] += 1
    newer = client.post("/api/v1/auth/password/forgot", json={"email": "a@example.com"})
    assert newer.status_code == 202
    assert client.post("/api/v1/auth/password/verify", json={"challenge_id": forgot.json["data"]["challenge_id"], "otp": first_recovery_otp}).json["code"] == "OTP_INVALID"
    forgot = newer
    dummy = client.post("/api/v1/auth/password/forgot", json={"email": "nobody@example.com"})
    assert forgot.status_code == dummy.status_code == 202
    assert forgot.json["message"] == dummy.json["message"]
    assert set(forgot.json["data"]) == set(dummy.json["data"])
    assert client.post("/api/v1/auth/password/verify", json={"challenge_id": dummy.json["data"]["challenge_id"], "otp": "000000"}).json["code"] == "OTP_INVALID"
    for _ in range(4):
        dummy_failure = client.post("/api/v1/auth/password/verify", json={"challenge_id": dummy.json["data"]["challenge_id"], "otp": "000000"})
    assert dummy_failure.json["code"] == "OTP_ATTEMPTS_EXCEEDED"
    grant = client.post("/api/v1/auth/password/verify", json={"challenge_id": forgot.json["data"]["challenge_id"], "otp": delivered[-1][2]})
    assert grant.status_code == 200
    reset_token = grant.json["data"]["reset_token"]
    reset = client.post("/api/v1/auth/password/reset", json={"reset_token": reset_token, "new_password": "another sufficiently long password"})
    assert reset.status_code == 200
    assert client.post("/api/v1/auth/password/reset", json={"reset_token": reset_token, "new_password": "another sufficiently long password"}).json["code"] == "RESET_TOKEN_INVALID"
    assert client.get("/api/v1/auth/me", headers=access).json["code"] == "TOKEN_REVOKED"
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "a sufficiently long password"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "another sufficiently long password"}).status_code == 200


def test_resend_expiry_limits_and_delivery_failure(auth, monkeypatch):
    client, delivered, clock, app = auth
    challenge, otp = register(client, delivered)
    cooldown = client.post("/api/v1/auth/otp/resend", json={"challenge_id": challenge})
    assert cooldown.status_code == 429 and cooldown.headers["Retry-After"]
    clock[0] += 61_000
    resent = client.post("/api/v1/auth/otp/resend", json={"challenge_id": challenge})
    assert resent.status_code == 202
    new_id = resent.json["data"]["challenge_id"]
    assert client.post("/api/v1/auth/register/verify", json={"challenge_id": challenge, "otp": otp}).json["code"] == "OTP_INVALID"
    for attempt in range(5):
        response = client.post("/api/v1/auth/register/verify", json={"challenge_id": new_id, "otp": "999999" if delivered[-1][2] != "999999" else "888888"})
    assert response.status_code == 429 and response.json["code"] == "OTP_ATTEMPTS_EXCEEDED"
    clock[0] += 301_000
    assert client.post("/api/v1/auth/register/verify", json={"challenge_id": new_id, "otp": delivered[-1][2]}).json["code"] == "OTP_EXPIRED"
    monkeypatch.setattr(EmailService, "send_registration_otp", lambda *args: (_ for _ in ()).throw(EmailDeliveryError()))
    failed = client.post("/api/v1/auth/register", json={"full_name": "B", "email": "b@example.com", "password": "a sufficiently long password"})
    assert failed.status_code == 503
    with app.app_context():
        assert OtpChallenge.query.filter_by(email="b@example.com").one().delivery_status == "FAILED"


def test_validation_and_guest_rejection(auth):
    client, delivered, _, app = auth
    assert client.post("/api/v1/auth/register", data="{", content_type="application/json").json["code"] == "INVALID_REQUEST"
    assert client.post("/api/v1/auth/register", json={"email": "a@example.com", "full_name": "A", "password": "short"}).status_code == 422
    assert client.post("/api/v1/auth/register/verify", json={"challenge_id": "x", "otp": "12345"}).status_code == 422
    assert client.get("/api/v1/auth/me").json["code"] == "UNAUTHORIZED"
    client.post("/api/v1/users", json={"id": "guest", "full_name": "Guest"})
    with app.app_context():
        user = db.session.get(User, "guest")
        user.email = "guest@example.com"
        db.session.commit()
    assert client.post("/api/v1/auth/login", json={"email": "guest@example.com", "password": "anything"}).json["code"] == "INVALID_CREDENTIALS"


def test_leading_zero_purpose_and_expired_jwt(auth, monkeypatch):
    client, delivered, clock, app = auth
    monkeypatch.setattr(auth_service.secrets, "randbelow", lambda maximum: 12345)
    challenge, otp = register(client, delivered)
    assert otp == "012345"
    assert client.post("/api/v1/auth/password/verify", json={"challenge_id": challenge, "otp": otp}).json["code"] == "OTP_INVALID"
    assert client.post("/api/v1/auth/register/verify", json={"challenge_id": challenge, "otp": otp}).status_code == 201
    with app.app_context():
        expired = create_access_token(identity="irrelevant", expires_delta=timedelta(seconds=-1))
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + expired}).json["code"] == "TOKEN_EXPIRED"


def test_recovery_delivery_failure_is_generic(auth, monkeypatch):
    client, delivered, clock, app = auth
    account(client, delivered)
    def fail(*args):
        raise EmailDeliveryError()
    monkeypatch.setattr(EmailService, "send_password_reset_otp", fail)
    real = client.post("/api/v1/auth/password/forgot", json={"email": "a@example.com"})
    dummy = client.post("/api/v1/auth/password/forgot", json={"email": "nobody@example.com"})
    assert real.status_code == dummy.status_code == 202
    assert real.json["message"] == dummy.json["message"]
    clock[0] += 61_000
    assert client.post("/api/v1/auth/otp/resend", json={"challenge_id": real.json["data"]["challenge_id"]}).status_code == 202
    assert client.post("/api/v1/auth/otp/resend", json={"challenge_id": dummy.json["data"]["challenge_id"]}).status_code == 202


def test_reset_grant_expiry(auth):
    client, delivered, clock, app = auth
    account(client, delivered)
    forgot = client.post("/api/v1/auth/password/forgot", json={"email": "a@example.com"})
    verified = client.post("/api/v1/auth/password/verify", json={"challenge_id": forgot.json["data"]["challenge_id"], "otp": delivered[-1][2]})
    assert verified.status_code == 200
    clock[0] += 601_000
    response = client.post("/api/v1/auth/password/reset", json={"reset_token": verified.json["data"]["reset_token"], "new_password": "another sufficiently long password"})
    assert response.json["code"] == "RESET_TOKEN_INVALID"
