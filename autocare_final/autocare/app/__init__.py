import os

from flask import Flask, jsonify, send_from_directory
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException

from config import Config

from .extensions import db, jwt
from .utils import ApiError


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    jwt.init_app(app)

    from . import models  # noqa: F401  (register models)
    from .routes import all_blueprints
    for bp in all_blueprints:
        app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    register_error_handlers(app)
    register_docs(app)

    @app.get("/")
    def frontend():
        return send_from_directory(os.path.join(os.path.dirname(__file__), "static"), "index.html")
    return app


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def api_error(e):
        return jsonify(error=e.message, details=e.details), e.status

    @app.errorhandler(ValidationError)
    def validation_error(e):
        return jsonify(error="Validation failed.", details=e.messages), 422

    @app.errorhandler(HTTPException)
    def http_error(e):
        return jsonify(error=e.description), e.code

    @app.errorhandler(Exception)
    def unexpected(e):
        app.logger.exception(e)
        db.session.rollback()
        return jsonify(error="Internal server error."), 500

    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify(error="Authentication required.", details=reason), 401

    @jwt.invalid_token_loader
    def bad_token(reason):
        return jsonify(error="Invalid token.", details=reason), 401

    @jwt.expired_token_loader
    def expired(header, payload):
        return jsonify(error="Token has expired."), 401


def register_docs(app):
    static = os.path.join(os.path.dirname(__file__), "static")

    @app.get("/openapi.yaml")
    def openapi():
        return send_from_directory(static, "openapi.yaml", mimetype="text/yaml")

    @app.get("/apidocs")
    def apidocs():
        return (
            "<!doctype html><title>AutoCare API</title>"
            '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui.css">'
            '<div id="ui"></div>'
            '<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-bundle.js"></script>'
            "<script>SwaggerUIBundle({url:'/openapi.yaml',dom_id:'#ui'})</script>"
        )

    @app.get("/health")
    def health():
        return jsonify(status="ok")
