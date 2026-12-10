import time
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.extensions import db
from app.models.subject import Subject
from app.repositories.subject_repository import SubjectRepository
from app.repositories.user_repository import UserRepository


class SubjectServiceError(Exception):
    def __init__(self, message: str, code: str, status_code: int, errors=None):
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.errors = errors


class SubjectService:
    @staticmethod
    def list_subjects(actor_id: str, page: int, limit: int, search: str | None = None):
        rows, total = SubjectRepository.list_by_user(
            user_id=actor_id,
            offset=(page - 1) * limit,
            limit=limit,
            search=search,
        )
        pages = (total + limit - 1) // limit
        return rows, {
            "pagination": {
                "page": page,
                "limit": limit,
                "total_items": total,
                "total_pages": pages,
                "has_next": page < pages,
                "has_previous": page > 1,
            }
        }

    @staticmethod
    def get(subject_id: int, actor_id: str) -> Subject:
        subject = SubjectRepository.get(subject_id)
        if subject is None:
            raise SubjectServiceError("Subject was not found", "SUBJECT_NOT_FOUND", 404)
        if subject.user_id != actor_id:
            raise SubjectServiceError("Forbidden", "FORBIDDEN", 403)
        return subject

    @staticmethod
    def create(actor_id: str, values: dict) -> Subject:
        if UserRepository.get(actor_id) is None:
            raise SubjectServiceError("User was not found", "USER_NOT_FOUND", 404)

        now_ms = int(time.time() * 1000)
        subject = Subject(
            user_id=actor_id,
            name=values["name"],
            code=values.get("code"),
            description=values.get("description"),
            color_hex=values.get("color_hex", "#4F46E5"),
            coverage_percent=0,
            created_at=now_ms,
            updated_at=now_ms,
        )
        try:
            SubjectRepository.add(subject)
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise SubjectServiceError("Could not create subject", "VALIDATION_ERROR", 422) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise SubjectServiceError("Could not save subject", "DATABASE_UNAVAILABLE", 503) from exc
        return subject

    @staticmethod
    def update(subject_id: int, actor_id: str, values: dict) -> Subject:
        subject = SubjectService.get(subject_id, actor_id)
        for key in ("name", "code", "description", "color_hex"):
            if key in values:
                setattr(subject, key, values[key])
        now_ms = int(time.time() * 1000)
        subject.updated_at = max(now_ms, subject.updated_at + 1)
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise SubjectServiceError("Could not update subject", "DATABASE_UNAVAILABLE", 503) from exc
        return subject

    @staticmethod
    def delete(subject_id: int, actor_id: str) -> None:
        subject = SubjectService.get(subject_id, actor_id)
        try:
            SubjectRepository.delete(subject)
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise SubjectServiceError("Could not delete subject", "DATABASE_UNAVAILABLE", 503) from exc
