from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flasgger import Swagger

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
swagger = Swagger(template={
    "securityDefinitions": {"Bearer": {"type": "apiKey", "name": "Authorization", "in": "header", "description": "Bearer <JWT>"}},
    "definitions": {
        "ChallengeRequest": {"type": "object", "required": ["challenge_id"], "properties": {"challenge_id": {"type": "string"}}},
        "OtpVerification": {"type": "object", "required": ["challenge_id", "otp"], "properties": {"challenge_id": {"type": "string"}, "otp": {"type": "string", "pattern": "^[0-9]{6}$"}}},
        "Envelope": {
            "type": "object",
            "required": ["success", "code", "message", "data", "errors", "meta"],
            "properties": {
                "success": {"type": "boolean"},
                "code": {"type": "string"},
                "message": {"type": "string"},
                "data": {"type": "object", "x-nullable": True},
                "errors": {"type": "object", "x-nullable": True},
                "meta": {"type": "object", "x-nullable": True},
            },
        },
        "SafeUser": {
            "type": "object",
            "required": ["id", "full_name", "email", "avatar_url", "university", "major", "auth_provider", "created_at"],
            "properties": {
                "id": {"type": "string"},
                "full_name": {"type": "string"},
                "email": {"type": "string", "x-nullable": True},
                "avatar_url": {"type": "string", "x-nullable": True},
                "university": {"type": "string", "x-nullable": True},
                "major": {"type": "string", "x-nullable": True},
                "auth_provider": {"type": "string"},
                "created_at": {"type": "integer", "format": "int64", "description": "Unix epoch milliseconds"},
            },
        },
        "UserEnvelope": {
            "allOf": [{"$ref": "#/definitions/Envelope"}, {"type": "object", "properties": {
                "data": {"type": "object", "required": ["user"], "properties": {"user": {"$ref": "#/definitions/SafeUser"}}},
            }}],
        },
        "LoginEnvelope": {
            "allOf": [{"$ref": "#/definitions/UserEnvelope"}, {"type": "object", "properties": {
                "data": {"type": "object", "required": ["user", "access_token", "refresh_token", "token_type", "expires_in", "refresh_expires_in"],
                         "properties": {"user": {"$ref": "#/definitions/SafeUser"}, "access_token": {"type": "string"},
                                        "refresh_token": {"type": "string"}, "token_type": {"type": "string"},
                                        "expires_in": {"type": "integer"}, "refresh_expires_in": {"type": "integer"}}},
            }}],
        },
    }
})
