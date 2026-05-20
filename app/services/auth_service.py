from __future__ import annotations

from ..extensions import db
from ..models import User
from ..repositories import get_user_repository


class AuthService:
    def __init__(self) -> None:
        self._users = get_user_repository()

    def register(self, name: str, email: str, password: str) -> tuple[User | None, str | None]:
        if self._users.email_exists(email):
            return None, "email_exists"
        user = User(name=name, email=email)
        user.set_password(password)
        self._users.add(user)
        self._users.commit()
        return user, None

    def authenticate(self, email: str, password: str) -> User | None:
        user = self._users.get_by_email(email)
        if user and user.check_password(password):
            return user
        return None

    def update_profile(self, user: User, profile_data: dict) -> User:
        for field in ("bio", "twitter_url", "instagram_url", "youtube_url", "linkedin_url"):
            if field in profile_data:
                setattr(user, field, profile_data[field])
        db.session.commit()
        return user

    def reset_password(self, user: User, new_password: str) -> None:
        user.set_password(new_password)
        db.session.commit()

    def get_user_for_reset_token(self, token: str) -> User | None:
        return User.verify_reset_password_token(token)


def get_auth_service() -> AuthService:
    return AuthService()
