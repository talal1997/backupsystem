from __future__ import annotations

from flask import Flask

from .config import Config
from .db import init_db
from .routes import bp


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config())

    init_db(app)
    app.register_blueprint(bp)

    return app


