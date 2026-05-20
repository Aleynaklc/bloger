# run.py
"""
Run script for SmartWrites Flask app.

Kullanım (geliştirme):
    # terminalde
    export FLASK_ENV=development        # mac/linux (opsiyonel)
    export OPENAI_API_KEY="..."         # eğer OpenAI kullanacaksan
    python run.py

Production (ör. gunicorn):
    # gunicorn -w 4 -b 0.0.0.0:8000 "run:app"
    # veya systemd / container içinde gunicorn kullan
"""

import os
from dotenv import load_dotenv
from app import create_app, db 



# .env dosyasını yükle (varsa)
basedir = os.path.abspath(os.path.dirname(__file__))
env_path = os.path.join(basedir, ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)

# Config seçeneği için env'den al ya da default DevelopmentConfig kullan
from app.config import DevelopmentConfig, ProductionConfig, TestingConfig

# Eğer ENV_CONFIG_NAME environment variable set edilmişse ona göre ayarla.
# Örn: ENV_CONFIG_NAME=ProductionConfig
config_name = os.getenv("ENV_CONFIG_NAME", "DevelopmentConfig")
config_map = {
    "DevelopmentConfig": DevelopmentConfig,
    "ProductionConfig": ProductionConfig,
    "TestingConfig": TestingConfig,
}

config_class = config_map.get(config_name, DevelopmentConfig)

# create_app factory'yi kullan

app = create_app(config_class=config_class)


if __name__ == "__main__":
   
    # DEBUG modu config tarafından kontrol edilir; yine de hızlıca override etmek istersen:
    debug_env = os.getenv("FLASK_DEBUG")
    debug_mode = app.config.get("DEBUG", False) or (debug_env == "1")

    host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_RUN_PORT", 5000))

    print(f"Starting SmartWrites on {host}:{port} (debug={debug_mode}) with config={config_class.__name__}")
    app.run(host=host, port=port, debug=debug_mode)
