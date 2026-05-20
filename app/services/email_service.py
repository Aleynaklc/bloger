"""Asenkron e-posta gönderimi."""
from __future__ import annotations

from threading import Thread

from flask import current_app, render_template
from flask_mail import Message

from ..extensions import mail
from ..models import User
from ..repositories import get_post_repository


def _send_async(app, msg: Message) -> None:
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            app.logger.exception("Mail send failed: %s", e)


class EmailService:
    def send(
        self,
        subject: str,
        recipients: list[str],
        template_name: str,
        context: dict | None = None,
        html_template: str | None = None,
    ) -> Thread:
        app = current_app._get_current_object()
        context = context or {}
        try:
            body = render_template(f"email/{template_name}.txt", **context)
        except Exception as e:
            current_app.logger.exception("Email template error: %s", e)
            body = ""

        msg = Message(
            subject=subject,
            recipients=list(recipients),
            body=body,
            sender=app.config.get("MAIL_DEFAULT_SENDER"),
        )
        if html_template:
            try:
                msg.html = render_template(f"email/{html_template}.html", **context)
            except Exception as e:
                current_app.logger.exception("Email HTML template error: %s", e)

        thr = Thread(target=_send_async, args=(app, msg))
        thr.daemon = True
        thr.start()
        return thr

    def notify_post_created(self, app, post_id: int, exclude_email: str, post_url: str) -> None:
        """Yeni fikir için yazar ve (yayında ise) abonelere bildirim."""
        from flask_babel import _

        with app.app_context():
            post = get_post_repository().get_by_id(post_id)
            if not post:
                return

            try:
                self.send(
                    subject=_("Fikriniz sisteme kaydedildi: %(title)s", title=post.title),
                    recipients=[post.author.email],
                    template_name="new_post_author",
                    html_template="new_post_author",
                    context={"author": post.author, "post": post, "post_url": post_url},
                )
            except Exception as e:
                app.logger.error("Author email error: %s", e)

            if post.status != "published":
                return

            recipients = [
                u.email
                for u in User.query.filter(User.email.isnot(None)).all()
                if u.email and u.email != exclude_email
            ]
            for recipient in recipients:
                try:
                    self.send(
                        subject=_("Ağda yeni bir fikir paylaşıldı: %(title)s", title=post.title),
                        recipients=[recipient],
                        template_name="new_post_subscriber",
                        html_template="new_post_subscriber",
                        context={"user": {"email": recipient}, "post": post, "post_url": post_url},
                    )
                except Exception as e:
                    app.logger.warning("Subscriber email error (%s): %s", recipient, e)


def get_email_service() -> EmailService:
    return EmailService()
