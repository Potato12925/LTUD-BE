from flask_jwt_extended import get_jwt_identity

from app.services.analytics_service import AnalyticsService, AnalyticsServiceError
from app.utils.response import error_response, success_response


class AnalyticsController:
    @staticmethod
    def get_overview(subject_id: int | None):
        try:
            data = AnalyticsService.get_overview(get_jwt_identity(), subject_id=subject_id)
        except AnalyticsServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)
        return success_response(data=data, message="Request successful", code="SUCCESS", status_code=200)

    @staticmethod
    def global_search(query: str | None, search_type: str, limit: int):
        try:
            data, meta = AnalyticsService.global_search(
                get_jwt_identity(),
                query=query,
                search_type=search_type,
                limit=limit,
            )
        except AnalyticsServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)
        return success_response(data=data, message="Request successful", code="SUCCESS", status_code=200, meta=meta)
