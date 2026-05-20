# app/__init__.py
import os
from flask import Flask, session, request, redirect, url_for
from .config import Config
from .extensions import db, migrate, login_manager, jwt, csrf_protect, mail, babel
from flask_login import current_user
import arrow
from datetime import datetime

def create_app(config_class=None):
    """
    Uygulama fabrikası. Config sınıfı verilebilir (test/prod için).
    """
    app = Flask(__name__, static_folder="static", template_folder="templates")

    # config yüklemesi (parametre verilmemişse env veya default Config)
    if config_class:
        app.config.from_object(config_class)
    else:
        app.config.from_object(Config)

    def get_locale():
        if 'language' in session:
            return session.get('language')
        # Kullanıcının tarayıcı dilini al, desteklenmiyorsa varsayılana (en) dön
        return request.accept_languages.best_match(app.config['LANGUAGES'])

    # Extensions init
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    jwt.init_app(app)
    csrf_protect.init_app(app)
    mail.init_app(app)
    babel.init_app(app, locale_selector=get_locale)

    # Blueprints (auth, blog, api) -- import içeride yapılır ki circular import olmasın
    from .auth.routes import auth_bp
    from .blog.routes import blog_bp
    # api blueprint opsiyonel, eğer oluşturduysan import et
    try:
        from .api.routes import api_bp # type: ignore
    except Exception:
        api_bp = None

    app.register_blueprint(auth_bp)
    app.register_blueprint(blog_bp, url_prefix="/blog")
    if api_bp:
        app.register_blueprint(api_bp, url_prefix="/api")
        csrf_protect.exempt(api_bp)  # API rotalarını CSRF kontrolünden çıkar

    # örnek basit index route (isteğe bağlı)
    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('blog.feed'))
        return redirect(url_for('blog.index'))

    @app.context_processor
    def inject_global_vars():
        """Injects variables into all templates."""
        if current_user.is_authenticated:
            return dict(unread_notification_count=current_user.unread_notification_count())
        return dict(unread_notification_count=0)

    import hashlib
    def hashlib_md5(s):
        if not s:
          return ""
        return hashlib.md5(s.encode('utf-8')).hexdigest()

    def timestamp_to_pretty_date(ts):
        """Converts a Unix timestamp to a human-readable string like '2 hours ago'."""
        return arrow.get(ts).humanize(locale=get_locale())

    app.jinja_env.filters['hashlib_md5'] = hashlib_md5
    app.jinja_env.filters['timestamp_to_pretty_date'] = timestamp_to_pretty_date

    return app