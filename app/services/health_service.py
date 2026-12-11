
from flask import current_app
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.services.redis_service import RedisService


class HealthService:

    @staticmethod
    def check_health():
        return {
            "status": "healthy",
            "version": current_app.config.get(
                "APP_VERSION", "1.0.0"
            )
        }

    @staticmethod
    def check_database_connection():
        try:
            db.session.execute(text("SELECT 1"))
            return True

        except SQLAlchemyError:
            db.session.rollback()

            current_app.logger.exception(
                "Database connection check failed"
            )

            return False

    @staticmethod
    def check_redis_connection():
        return RedisService.ping()
