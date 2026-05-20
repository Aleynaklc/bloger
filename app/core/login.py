from __future__ import annotations

from ..extensions import db, login_manager
from ..models import User


def register_login_handlers() -> None:
    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        return db.session.get(User, int(user_id))
