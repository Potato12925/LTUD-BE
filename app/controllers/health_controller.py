from app.services.health_service import HealthService
from app.utils.response import success_response, error_response


class HealthController:

    @staticmethod
    def check_health():
        result = HealthService.check_health()

        return success_response(
            data=result,
            message="Backend is running",
            code="SUCCESS",
            status_code=200
        )

    @staticmethod
    def check_database_connection():
        connected = HealthService.check_database_connection()

        if connected:
            return success_response(
                data={
                    "connected": True
                },
                message="Database connection is successful",
                code="SUCCESS",
                status_code=200
            )

        return error_response(
            message="Database connection is unavailable",
            code="DATABASE_UNAVAILABLE",
            status_code=503
        )

    @staticmethod
    def check_redis_connection():
        connected = HealthService.check_redis_connection()

        if connected:
            return success_response(
                data={
                    "connected": True
                },
                message="Redis connection is successful",
                code="SUCCESS",
                status_code=200
            )

        return error_response(
            message="Redis connection is unavailable",
            code="REDIS_UNAVAILABLE",
            status_code=503
        )
