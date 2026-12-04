from flask import Flask

from config import Config
from app.extensions import db, migrate, jwt, swagger


def create_app(config_override=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_override:
        app.config.update(config_override)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    swagger.init_app(app)

    from app import models
    from app.routes.health_routes import health_bp
    from app.routes.user_routes import user_bp

    app.register_blueprint(health_bp, url_prefix="/api/v1")
    app.register_blueprint(user_bp, url_prefix="/api/v1")
    return app
