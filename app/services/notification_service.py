from __future__ import annotations

from ..extensions import db
from ..models import Notification, User


class NotificationService:
    def list_for_user(self, user: User) -> list[Notification]:
        return user.notifications.order_by(Notification.timestamp.desc()).all()

    def mark_all_read(self, user: User) -> None:
        for n in user.notifications.filter_by(is_read=False):
            n.is_read = True
        db.session.commit()


def get_notification_service() -> NotificationService:
    return NotificationService()
