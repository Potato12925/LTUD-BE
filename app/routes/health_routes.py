from flask import Blueprint
from app.controllers.health_controller import HealthController

health_bp = Blueprint("health", __name__)

@health_bp.route("/health", methods=["GET"])
def check_health():
    """
    Check backend health
    ---
    tags:
      - Health
    summary: Check backend status
    description: Check whether the backend is running
    responses:
      200:
        description: Backend is running successfully
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Backend is running
            version:
              type: string
              example: "1.0.0"
    """
    return HealthController.check_health()