from flask import jsonify
from app.services.health_service import HealthService

class HealthController:

    @staticmethod
    def check_health():
        result = HealthService.check_health()

        return jsonify(result), 200