"""
SmartWrites uygulama fabrikası.

Katmanlar:
  blueprints/  → HTTP (ince controller)
  services/    → iş kuralları
  repositories/→ veri erişimi
  models/      → ORM
"""
from __future__ import annotations

import os
from typing import Type

from flask import Flask, request, session

from .config import Config, get_config
from .core import (
    ensure_database_schema,
    register_blueprints,
    register_login_handlers,
    register_template_helpers,
)
from .extensions import babel, csrf_protect, db, jwt, login_manager, mail, migrate

# Flask-Migrate model keşfi
from . import models as _models  # noqa: F401


def create_app(config_class: Type[Config] | str | None = None) -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")

    if config_class is None:
        app.config.from_object(get_config())
    elif isinstance(config_class, str):
        app.config.from_object(get_config(config_class))
    else:
        app.config.from_object(config_class)

    _init_extensions(app)

    with app.app_context():
        try:
            ensure_database_schema()
        except Exception as e:
            app.logger.warning("Database schema sync skipped: %s", e)

    register_login_handlers()
    register_blueprints(app)
    register_template_helpers(app, _make_locale_selector(app))

    from .cli import register_commands
    register_commands(app)

    return app


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    jwt.init_app(app)
    csrf_protect.init_app(app)
    mail.init_app(app)
    babel.init_app(app, locale_selector=_make_locale_selector(app))


def _make_locale_selector(app: Flask):
    def get_locale():
        if "language" in session:
            return session.get("language")
        return request.accept_languages.best_match(app.config["LANGUAGES"])

    return get_locale


__all__ = ["create_app", "db"]
