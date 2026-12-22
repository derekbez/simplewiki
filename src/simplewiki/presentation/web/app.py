"""Build the Flask app for the web interface."""

from flask import Flask
from flask_wtf.csrf import CSRFProtect

from simplewiki.application.wiki_service import WikiService

from .routes import blueprint

MAX_SUBMISSION_SIZE = 1024 * 1024  # 1 MB


def create_app(service: WikiService, secret_key: str) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secret_key,
        MAX_CONTENT_LENGTH=MAX_SUBMISSION_SIZE,
        # Flask also limits each form field to 500 KB by default. Use one
        # limit for the whole submission so the rule is easy to explain.
        MAX_FORM_MEMORY_SIZE=MAX_SUBMISSION_SIZE,
    )
    app.extensions["wiki_service"] = service
    # Checks the CSRF token on every POST request.
    CSRFProtect(app)
    app.register_blueprint(blueprint)
    return app
