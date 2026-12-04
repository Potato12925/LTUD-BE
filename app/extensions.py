from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flasgger import Swagger

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
swagger = Swagger(template={
    "definitions": {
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
        }
    }
})
