import logging

from app import create_app


def test_request_logs_have_shared_request_id_and_single_handler(tmp_path, capsys):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'logging.db').as_posix()}",
        "SECRET_KEY": "s" * 40,
        "JWT_SECRET_KEY": "j" * 40,
        "OTP_HMAC_KEY": "o" * 40,
        "LOG_LEVEL": "DEBUG",
    })
    # Reconfigure explicitly to validate idempotent setup.
    from app.utils.logging_config import configure_logging
    configure_logging(app)
    configure_logging(app)
    assert sum(getattr(handler, "_shared_console_handler", False) for handler in app.logger.handlers) == 1

    with app.test_client() as client:
        response = client.get("/api/v1/health", headers={"X-Request-ID": "a17e0000-0000-4000-8000-000000000001"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "a17e0000-0000-4000-8000-000000000001"
    output = capsys.readouterr().err
    records = [line for line in output.splitlines() if "GET health.check_health" in line]
    assert len(records) == 1
    assert "[a17e0000-0000-4000-8000-000000000001]" in records[0]
    assert "api_code=SUCCESS" in records[0]


def test_invalid_auth_configuration_logs_names_without_values(tmp_path, capsys):
    app = create_app({
        "TESTING": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'auth-logging.db').as_posix()}",
        "SECRET_KEY": "short-secret-value",
        "JWT_SECRET_KEY": "j" * 40,
        "OTP_HMAC_KEY": "REPLACE_WITH_PRIVATE_KEY",
        "LOG_LEVEL": "DEBUG",
    })
    with app.test_client() as client:
        response = client.post("/api/v1/auth/register", json={
            "full_name": "Test User", "email": "test@example.com", "password": "a sufficiently long password",
        })

    assert response.status_code == 503
    assert set(response.json) == {"success", "code", "message", "data", "errors", "meta"}
    messages = capsys.readouterr().err
    assert "SECRET_KEY" in messages and "OTP_HMAC_KEY" in messages
    assert "short-secret-value" not in messages
    assert "REPLACE_WITH_PRIVATE_KEY" not in messages


def test_unhandled_exception_is_logged_but_not_returned(tmp_path, capsys):
    app = create_app({
        "TESTING": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'exception.db').as_posix()}",
        "SECRET_KEY": "s" * 40,
        "JWT_SECRET_KEY": "j" * 40,
        "OTP_HMAC_KEY": "o" * 40,
        "LOG_LEVEL": "DEBUG",
    })

    @app.get("/test-unhandled-error")
    def unhandled_error():
        raise RuntimeError("controlled test failure")

    response = app.test_client().get("/test-unhandled-error", headers={"X-Request-ID": "a17e0000-0000-4000-8000-000000000002"})
    assert response.status_code == 500
    assert "controlled test failure" not in response.get_data(as_text=True)
    output = capsys.readouterr().err
    assert "Unhandled request error" in output
    assert "RuntimeError: controlled test failure" in output
    assert "[a17e0000-0000-4000-8000-000000000002]" in output
