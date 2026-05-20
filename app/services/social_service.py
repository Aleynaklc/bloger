from __future__ import annotations

from ..extensions import db
from ..models import User


class SocialService:
    def follow(self, follower: User, followed: User) -> None:
        follower.follow(followed)
        followed.add_notification(
            "new_follower",
            {"actor_name": follower.name, "actor_id": follower.id},
        )
        db.session.commit()

    def unfollow(self, follower: User, followed: User) -> None:
        follower.unfollow(followed)
        db.session.commit()


def get_social_service() -> SocialService:
    return SocialService()
