from flask import request
from flask_jwt_extended import get_jwt, get_jwt_identity
from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.schemas.auth_schema import (
    ChallengeSchema, EmailSchema, LoginSchema, RegisterSchema,
    ResetSchema, VerifySchema, normalize_email,
)
from app.services.auth_service import AuthError, AuthService
from app.utils.response import error_response, success_response


class AuthController:
    @staticmethod
    def _load_request(schema):
        if not request.is_json:
            return None, error_response("JSON content type required", "INVALID_REQUEST", 400)
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return None, error_response("A JSON object is required", "INVALID_REQUEST", 400)
        if isinstance(payload.get("email"), str):
            payload["email"] = payload["email"].strip().lower()
        try:
            return normalize_email(schema().load(payload)), None
        except ValidationError as exc:
            return None, error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)

    @staticmethod
    def register():
        data, error = AuthController._load_request(RegisterSchema)
        if error:
            return error
        try:
            result = AuthService.register(data, request.remote_addr)
        except AuthError as exc:
            db.session.rollback()
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            db.session.rollback()
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Otp sent", "OTP_SENT", 202, headers={"Cache-Control": "no-store"})

    @staticmethod
    def register_verify():
        data, error = AuthController._load_request(VerifySchema)
        if error:
            return error
        try:
            result = AuthService.verify(data["challenge_id"], data["otp"], "REGISTER", request.remote_addr)
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Register success", "REGISTER_SUCCESS", 201, headers={"Cache-Control": "no-store"})

    @staticmethod
    def resend():
        data, error = AuthController._load_request(ChallengeSchema)
        if error:
            return error
        try:
            result = AuthService.resend(data["challenge_id"], request.remote_addr)
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Otp sent", "OTP_SENT", 202, headers={"Cache-Control": "no-store"})

    @staticmethod
    def login():
        data, error = AuthController._load_request(LoginSchema)
        if error:
            return error
        try:
            result = AuthService.login(data["email"], data["password"], request.remote_addr)
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Login success", "LOGIN_SUCCESS", headers={"Cache-Control": "no-store"})

    @staticmethod
    def forgot():
        data, error = AuthController._load_request(EmailSchema)
        if error:
            return error
        try:
            result = AuthService.forgot(data, request.remote_addr)
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Password recovery requested", "PASSWORD_RESET_REQUESTED", 202, headers={"Cache-Control": "no-store"})

    @staticmethod
    def password_verify():
        data, error = AuthController._load_request(VerifySchema)
        if error:
            return error
        try:
            result = AuthService.verify(data["challenge_id"], data["otp"], "PASSWORD_RESET", request.remote_addr)
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Otp verified", "OTP_VERIFIED", headers={"Cache-Control": "no-store"})

    @staticmethod
    def reset():
        data, error = AuthController._load_request(ResetSchema)
        if error:
            return error
        try:
            AuthService.reset(data["reset_token"], data["new_password"])
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(None, "Password reset success", "PASSWORD_RESET_SUCCESS", headers={"Cache-Control": "no-store"})

    @staticmethod
    def refresh():
        try:
            result = AuthService.refresh(get_jwt())
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Token refreshed", "TOKEN_REFRESHED", headers={"Cache-Control": "no-store"})

    @staticmethod
    def logout():
        try:
            AuthService.logout(get_jwt())
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(None, "Logout success", "LOGOUT_SUCCESS", headers={"Cache-Control": "no-store"})

    @staticmethod
    def me():
        try:
            result = AuthService.me(get_jwt_identity())
        except AuthError as exc:
            return error_response(str(exc), exc.code, exc.status, headers={"Cache-Control": "no-store", **({"Retry-After": str(exc.retry_after)} if exc.retry_after else {})})
        except SQLAlchemyError:
            return error_response("Database unavailable", "DATABASE_UNAVAILABLE", 503)
        return success_response(result, "Success", "SUCCESS", headers={"Cache-Control": "no-store"})


