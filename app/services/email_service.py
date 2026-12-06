import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from flask import current_app


class EmailDeliveryError(Exception):
    pass


class EmailService:
    @staticmethod
    def send(to_email: str, subject: str, body: str) -> None:
        config = current_app.config
        if not all((config.get("SMTP_USERNAME"), config.get("SMTP_APP_PASSWORD"), config.get("SMTP_FROM_EMAIL"))):
            raise EmailDeliveryError("SMTP is not configured")
        message = EmailMessage()
        message["From"] = formataddr((config["SMTP_FROM_NAME"], config["SMTP_FROM_EMAIL"]))
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body)
        try:
            with smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=config["SMTP_TIMEOUT_SECONDS"]) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(config["SMTP_USERNAME"], config["SMTP_APP_PASSWORD"])
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            raise EmailDeliveryError("Email delivery unavailable") from exc

    @staticmethod
    def send_registration_otp(email: str, otp: str, ttl: int) -> None:
        EmailService.send(email, "LearnGraph email verification", f"Your registration code is {otp}. It expires in {ttl // 60} minutes. Ignore this email if you did not register.")

    @staticmethod
    def send_password_reset_otp(email: str, otp: str, ttl: int) -> None:
        EmailService.send(email, "LearnGraph password recovery", f"Your password recovery code is {otp}. It expires in {ttl // 60} minutes. Ignore this email if you did not request recovery.")

    @staticmethod
    def send_password_changed_notice(email: str) -> None:
        EmailService.send(email, "LearnGraph password changed", "Your LearnGraph password was changed. If this was not you, contact support.")
