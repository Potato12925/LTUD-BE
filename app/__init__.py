from flask import Flask

from config import Config
from app.extensions import db, migrate, jwt, swagger

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    swagger.init_app(app)

    # Import database models
    from app import models

    # Register routes
    from app.routes.health_routes import health_bp

    app.register_blueprint(
        health_bp,
        url_prefix="/api/v1"
    )

    return app