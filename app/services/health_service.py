from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db


class HealthService:

    @staticmethod
    def check_health():
        return {
            "status": "success",
            "message": "Backend is running",
            "version": "1.0.0"
        }

    @staticmethod
    def check_database_connection():
        try:
            db.session.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            db.session.rollback()
            return False
