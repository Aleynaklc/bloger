"""
Uygulama giriş noktası.

Geliştirme:
  python run.py
  # veya
  FLASK_APP=run:app flask run --port 5001

CLI:
  flask --app run:app init-db
"""
from __future__ import annotations

import os

from app import create_app
from app.cli import register_commands

app = create_app()
register_commands(app)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5001"))
    app.run(debug=app.config.get("DEBUG", True), host="127.0.0.1", port=port)
