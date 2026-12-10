from marshmallow import ValidationError

from app.schemas.subject_schema import (
    SubjectCreateSchema,
    SubjectUpdateSchema,
    serialize_subject,
)
from app.services.subject_service import SubjectService, SubjectServiceError
from app.utils.response import error_response, success_response


class SubjectController:
    @staticmethod
    def _run(action, created=False, deleted=False):
        try:
            result = action()
            if deleted:
                return success_response(data=None, message="Subject deleted", code="SUCCESS")
            if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
                subjects, meta = result
                data = [serialize_subject(subject) for subject in subjects]
            else:
                data, meta = serialize_subject(result), None
            return success_response(
                data=data,
                message="Subject created" if created else "Request successful",
                code="CREATED" if created else "SUCCESS",
                status_code=201 if created else 200,
                meta=meta,
            )
        except SubjectServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)

    @staticmethod
    def list_subjects(actor_id: str, page: int, limit: int, search: str | None = None):
        return SubjectController._run(lambda: SubjectService.list_subjects(actor_id, page, limit, search))

    @staticmethod
    def get(subject_id: int, actor_id: str):
        return SubjectController._run(lambda: SubjectService.get(subject_id, actor_id))

    @staticmethod
    def create(actor_id: str, payload: dict):
        try:
            values = SubjectCreateSchema().load(payload)
        except ValidationError as exc:
            return error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)
        return SubjectController._run(lambda: SubjectService.create(actor_id, values), created=True)

    @staticmethod
    def update(subject_id: int, actor_id: str, payload: dict):
        try:
            values = SubjectUpdateSchema().load(payload)
            if not values:
                raise ValidationError({"_schema": ["At least one writable field is required"]})
        except ValidationError as exc:
            return error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)
        return SubjectController._run(lambda: SubjectService.update(subject_id, actor_id, values))

    @staticmethod
    def delete(subject_id: int, actor_id: str):
        return SubjectController._run(lambda: SubjectService.delete(subject_id, actor_id), deleted=True)
