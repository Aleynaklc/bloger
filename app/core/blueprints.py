"""Blueprint kayıt merkezi."""
from __future__ import annotations

from flask import Flask

from ..extensions import csrf_protect


def register_blueprints(app: Flask) -> None:
    from ..blueprints.auth import auth_bp
    from ..blueprints.blog import blog_bp
    from ..blueprints.api import api_bp
    from ..blueprints.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(blog_bp, url_prefix="/blog")
    app.register_blueprint(api_bp, url_prefix="/api")
    csrf_protect.exempt(api_bp)
