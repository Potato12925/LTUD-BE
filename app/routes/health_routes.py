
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
    description: Check whether the backend is running.
    produces:
      - application/json
    responses:
      200:
        description: Backend is running successfully
        schema:
          type: object
          properties:
            success:
              type: boolean
            code:
              type: string
            message:
              type: string
            data:
              type: object
              properties:
                status:
                  type: string
                version:
                  type: string
            errors:
              type: object
            meta:
              type: object
        examples:
          application/json:
            success: true
            code: SUCCESS
            message: Backend is running
            data:
              status: healthy
              version: "1.0.0"
            errors: null
            meta: null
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
    produces:
      - application/json
    responses:
      200:
        description: Database connection is successful
        schema:
          type: object
          properties:
            success:
              type: boolean
            code:
              type: string
            message:
              type: string
            data:
              type: object
              properties:
                connected:
                  type: boolean
            errors:
              type: object
            meta:
              type: object
        examples:
          application/json:
            success: true
            code: SUCCESS
            message: Database connection is successful
            data:
              connected: true
            errors: null
            meta: null
      503:
        description: Database is unavailable
        schema:
          type: object
          properties:
            success:
              type: boolean
            code:
              type: string
            message:
              type: string
            data:
              type: object
            errors:
              type: object
            meta:
              type: object
        examples:
          application/json:
            success: false
            code: DATABASE_UNAVAILABLE
            message: Database connection is unavailable
            data: null
            errors: null
            meta: null
    """
    return HealthController.check_database_connection()


@health_bp.route("/health/redis", methods=["GET"])
def check_redis_connection():
    """
    Check Redis connectivity
    ---
    tags:
      - Health
    summary: Check Redis connection
    description: Executes a lightweight PING command to verify Redis connectivity.
    produces:
      - application/json
    responses:
      200:
        description: Redis connection is successful
        schema:
          type: object
          properties:
            success:
              type: boolean
            code:
              type: string
            message:
              type: string
            data:
              type: object
              properties:
                connected:
                  type: boolean
            errors:
              type: object
              x-nullable: true
            meta:
              type: object
              x-nullable: true
        examples:
          application/json:
            success: true
            code: SUCCESS
            message: Redis connection is successful
            data:
              connected: true
            errors: null
            meta: null
      503:
        description: Redis is unavailable
        schema:
          type: object
          properties:
            success:
              type: boolean
            code:
              type: string
            message:
              type: string
            data:
              type: object
              x-nullable: true
            errors:
              type: object
              x-nullable: true
            meta:
              type: object
              x-nullable: true
        examples:
          application/json:
            success: false
            code: REDIS_UNAVAILABLE
            message: Redis connection is unavailable
            data: null
            errors: null
            meta: null
    """
    return HealthController.check_redis_connection()
