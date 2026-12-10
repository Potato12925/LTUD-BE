from io import BytesIO
from unittest.mock import MagicMock, patch

import pytest
import requests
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
            "JWT_SECRET_KEY": "test-jwt-secret",
            "OTP_HMAC_KEY": "test-otp-key",
            "AI_SERVICE_URL": "http://127.0.0.1:5001",
            "AI_INTERNAL_API_KEY": "shared-internal-key",
        },
        log_startup=False,
    )
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _auth_headers(app):
    with app.app_context():
        ts = now_ms()
        user = User(
            id="user-ai-1",
            full_name="AI Tester",
            email="aitester@example.com",
            auth_provider="EMAIL",
            email_verified_at=ts,
            auth_version=1,
            created_at=ts,
        )
        session = AuthSession(
            id="sess-ai-1",
            user_id=user.id,
            refresh_jti="jti-ai-1",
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


def _mock_ai_response(status_code=200, body=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = body if body is not None else {
        "success": True,
        "code": "SUCCESS",
        "message": "OK",
        "data": {"nodes": [], "edges": []},
        "errors": None,
        "meta": None,
    }
    return resp


def test_ai_endpoints_require_jwt(client):
    for path in (
        "/api/v1/ai/documents/extract-graph",
        "/api/v1/ai/documents/extract-graph-pdf",
        "/api/v1/ai/graph/layout",
    ):
        resp = client.post(path, json={})
        assert resp.status_code == 401
        assert resp.get_json()["code"] == "UNAUTHORIZED"


def test_extract_graph_validation_error_returns_422(client):
    headers = _auth_headers(client.application)
    resp = client.post(
        "/api/v1/ai/documents/extract-graph",
        headers=headers,
        json={"subject_name": "ML"},
    )
    assert resp.status_code == 422
    assert resp.get_json()["code"] == "VALIDATION_ERROR"


def test_extract_graph_happy_path_forwards_internal_key(client):
    headers = _auth_headers(client.application)
    upstream = _mock_ai_response(
        200,
        {
            "success": True,
            "code": "SUCCESS",
            "message": "Extracted",
            "data": {
                "extracted_markdown": "# Bias",
                "ocr_engine_used": "paddleocr_vl",
                "used_vision_fallback": False,
                "nodes": [{"canonical_key": "bias", "title": "Bias"}],
                "edges": [],
                "warnings": [],
            },
            "errors": None,
            "meta": None,
        },
    )

    with patch("app.services.ai_service.requests.post", return_value=upstream) as mock_post:
        resp = client.post(
            "/api/v1/ai/documents/extract-graph",
            headers=headers,
            json={
                "subject_name": "Machine Learning",
                "document_title": "Bias",
                "image_base64": "ZmFrZQ==",
                "mime_type": "image/png",
            },
        )

    assert resp.status_code == 200
    body = resp.get_json()
    assert set(body.keys()) == {"success", "code", "message", "data", "errors", "meta"}
    assert body["success"] is True
    assert body["data"]["ocr_engine_used"] == "paddleocr_vl"
    assert mock_post.call_args.kwargs["headers"]["X-Internal-Key"] == "shared-internal-key"
    assert mock_post.call_args.args[0] == "http://127.0.0.1:5001/internal/v1/extract-graph"


def test_extract_graph_timeout_returns_504(client):
    headers = _auth_headers(client.application)
    with patch("app.services.ai_service.requests.post", side_effect=requests.Timeout("timed out")):
        resp = client.post(
            "/api/v1/ai/documents/extract-graph",
            headers=headers,
            json={
                "subject_name": "ML",
                "document_title": "Bias",
                "image_base64": "ZmFrZQ==",
            },
        )
    assert resp.status_code == 504
    assert resp.get_json()["code"] == "AI_SERVICE_TIMEOUT"


def test_extract_graph_upstream_422_and_401_mapping(client):
    headers = _auth_headers(client.application)
    payload = {"subject_name": "ML", "document_title": "Bias", "image_base64": "ZmFrZQ=="}

    unreadable = _mock_ai_response(
        422,
        {"success": False, "code": "UNREADABLE_DOCUMENT", "message": "Too blurry", "data": None, "errors": None, "meta": None},
    )
    with patch("app.services.ai_service.requests.post", return_value=unreadable):
        resp = client.post("/api/v1/ai/documents/extract-graph", headers=headers, json=payload)
    assert resp.status_code == 422
    assert resp.get_json()["code"] == "UNREADABLE_DOCUMENT"

    bad_internal_key = _mock_ai_response(
        401,
        {"success": False, "code": "UNAUTHORIZED", "message": "Invalid internal key", "data": None, "errors": None, "meta": None},
    )
    with patch("app.services.ai_service.requests.post", return_value=bad_internal_key):
        resp = client.post("/api/v1/ai/documents/extract-graph", headers=headers, json=payload)
    assert resp.status_code == 502
    assert resp.get_json()["code"] == "AI_SERVICE_ERROR"


def test_extract_graph_pdf_missing_file_and_happy_path(client):
    headers = _auth_headers(client.application)

    resp_missing = client.post(
        "/api/v1/ai/documents/extract-graph-pdf",
        headers=headers,
        data={"subject_name": "ML"},
        content_type="multipart/form-data",
    )
    assert resp_missing.status_code == 422
    assert resp_missing.get_json()["code"] == "VALIDATION_ERROR"

    upstream = _mock_ai_response(
        200,
        {
            "success": True,
            "code": "SUCCESS",
            "message": "OK",
            "data": {"total_pages": 2, "pages_processed": 2, "nodes": [], "edges": []},
            "errors": None,
            "meta": None,
        },
    )
    with patch("app.services.ai_service.requests.post", return_value=upstream) as mock_post:
        resp_ok = client.post(
            "/api/v1/ai/documents/extract-graph-pdf",
            headers=headers,
            data={"subject_name": "ML", "file": (BytesIO(b"%PDF-1.4\n"), "slides.pdf")},
            content_type="multipart/form-data",
        )
    assert resp_ok.status_code == 200
    assert resp_ok.get_json()["data"]["total_pages"] == 2
    assert mock_post.call_args.args[0] == "http://127.0.0.1:5001/internal/v1/extract-graph-pdf"


def test_layout_graph_happy_path(client):
    headers = _auth_headers(client.application)
    upstream = _mock_ai_response(
        200,
        {
            "success": True,
            "code": "SUCCESS",
            "message": "OK",
            "data": {"nodes": [{"canonical_key": "bias", "pos_x": 0.5, "pos_y": 0.5, "pos_z": 0.5}], "edges": []},
            "errors": None,
            "meta": None,
        },
    )
    with patch("app.services.ai_service.requests.post", return_value=upstream) as mock_post:
        resp = client.post(
            "/api/v1/ai/graph/layout",
            headers=headers,
            json={"nodes": [{"canonical_key": "bias"}]},
        )
    assert resp.status_code == 200
    assert resp.get_json()["data"]["nodes"][0]["canonical_key"] == "bias"
    assert mock_post.call_args.args[0] == "http://127.0.0.1:5001/internal/v1/layout-graph"
