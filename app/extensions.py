# app/extensions.py
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_jwt_extended import JWTManager
from flask_wtf import CSRFProtect
from flask_mail import Mail, Message
from flask_babel import Babel
import threading
# Oluştur: import edip create_app içinde init_app çağıracağız
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
jwt = JWTManager()
csrf_protect = CSRFProtect()
mail = Mail()
babel = Babel()
# LoginManager ayarları (opsiyonel)
login_manager.login_view = "auth.login"
login_manager.login_message = "Lütfen giriş yapın."
