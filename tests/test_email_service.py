import pytest
from app import create_app
from app.services.email_service import EmailService, EmailDeliveryError


def test_smtp_starttls_and_message(monkeypatch):
    app = create_app({"TESTING": True, "SMTP_USERNAME": "sender@gmail.com", "SMTP_APP_PASSWORD": "test-only",
                      "SMTP_FROM_EMAIL": "sender@gmail.com", "SMTP_HOST": "smtp.gmail.com", "SMTP_PORT": 587,
                      "SMTP_TIMEOUT_SECONDS": 3})
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            calls.append((host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def starttls(self, context):
            assert context is not None
            calls.append("tls")

        def login(self, username, password):
            calls.append("login")

        def send_message(self, message):
            calls.append(message)

    monkeypatch.setattr("app.services.email_service.smtplib.SMTP", FakeSMTP)
    with app.app_context():
        EmailService.send_registration_otp("recipient@example.com", "012345", 300)
    assert calls[0] == ("smtp.gmail.com", 587, 3)
    assert calls[1:3] == ["tls", "login"]
    assert "012345" in calls[3].get_content()
    assert "password" not in calls[3].get_content().lower()


def test_smtp_unconfigured_and_timeout(monkeypatch):
    app = create_app({"TESTING": True, "SMTP_USERNAME": "", "SMTP_APP_PASSWORD": "", "SMTP_FROM_EMAIL": ""})
    with app.app_context(), pytest.raises(EmailDeliveryError):
        EmailService.send_registration_otp("recipient@example.com", "012345", 300)
    app.config.update(SMTP_USERNAME="sender@gmail.com", SMTP_APP_PASSWORD="test-only", SMTP_FROM_EMAIL="sender@gmail.com")
    def timeout(*args, **kwargs):
        raise TimeoutError()
    monkeypatch.setattr("app.services.email_service.smtplib.SMTP", timeout)
    with app.app_context(), pytest.raises(EmailDeliveryError):
        EmailService.send_password_reset_otp("recipient@example.com", "012345", 300)
