from flask import jsonify
from app.services.health_service import HealthService

class HealthController:

    @staticmethod
    def check_health():
        result = HealthService.check_health()

        return jsonify(result), 200

    @staticmethod
    def check_database_connection():
        connected = HealthService.check_database_connection()
        if connected:
            return jsonify({
                "status": "success",
                "message": "Database connection is successful"
            }), 200

        return jsonify({
            "status": "error",
            "message": "Database connection is unavailable"
        }), 503
