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


@health_bp.route("/health/database", methods=["GET"])
def check_database_connection():
    """
    Check database connectivity
    ---
    tags:
      - Health
    summary: Check database connection
    description: Executes a lightweight query to verify database connectivity.
    responses:
      200:
        description: Database connection is successful
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Database connection is successful
      503:
        description: Database is unavailable
        schema:
          type: object
          properties:
            status:
              type: string
              example: error
            message:
              type: string
              example: Database connection is unavailable
    """
    return HealthController.check_database_connection()
