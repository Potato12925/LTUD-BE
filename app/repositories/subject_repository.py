from sqlalchemy import or_

from app.extensions import db
from app.models.subject import Subject


class SubjectRepository:
    @staticmethod
    def get(subject_id: int) -> Subject | None:
        return db.session.get(Subject, subject_id)

    @staticmethod
    def list_by_user(
        user_id: str,
        offset: int,
        limit: int,
        search: str | None = None,
    ) -> tuple[list[Subject], int]:
        query = Subject.query.filter(Subject.user_id == user_id)
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Subject.name.ilike(pattern),
                    Subject.code.ilike(pattern),
                )
            )
        query = query.order_by(Subject.updated_at.desc(), Subject.id.desc())
        total = query.count()
        return query.offset(offset).limit(limit).all(), total

    @staticmethod
    def add(subject: Subject) -> None:
        db.session.add(subject)

    @staticmethod
    def delete(subject: Subject) -> None:
        db.session.delete(subject)

    @staticmethod
    def flush() -> None:
        db.session.flush()
