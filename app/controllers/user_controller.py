from marshmallow import ValidationError
from flask import request
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity

from app.schemas.user_schema import (
    UserCreateSchema, UserUpdateSchema, serialize_user,
)
from app.services.user_service import UserService, UserServiceError
from app.utils.response import error_response, success_response


class UserController:
    @staticmethod
    def _actor_id():
        if not request.headers.get("Authorization"):
            return None
        verify_jwt_in_request()
        return get_jwt_identity()

    @staticmethod
    def _run(action, created=False, deleted=False):
        try:
            result = action()
            if deleted:
                return success_response(data=None, message="User deleted", code="SUCCESS")
            if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
                users, meta = result
                data = [serialize_user(user) for user in users]
            else:
                data, meta = serialize_user(result), None
            return success_response(data=data, message="User created" if created else "Request successful",
                                    code="CREATED" if created else "SUCCESS",
                                    status_code=201 if created else 200, meta=meta)
        except UserServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)

    @staticmethod
    def list_users(page, limit):
        return UserController._run(lambda: UserService.list_users(page, limit))

    @staticmethod
    def get(user_id):
        return UserController._run(lambda: UserService.get(user_id, UserController._actor_id()))

    @staticmethod
    def create(payload):
        try:
            values = UserCreateSchema().load(payload)
        except ValidationError as exc:
            return error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)
        return UserController._run(lambda: UserService.create(values), created=True)

    @staticmethod
    def update(user_id, payload):
        try:
            values = UserUpdateSchema().load(payload)
            if not values:
                raise ValidationError({"_schema": ["At least one writable field is required"]})
        except ValidationError as exc:
            return error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)
        return UserController._run(lambda: UserService.update(user_id, values, UserController._actor_id()))

    @staticmethod
    def delete(user_id):
        return UserController._run(lambda: UserService.delete(user_id, UserController._actor_id()), deleted=True)
