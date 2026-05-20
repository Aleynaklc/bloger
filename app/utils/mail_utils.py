# app/utils/mail_utils.py (güncelle)
from threading import Thread
from flask import render_template, current_app
from flask_mail import Message
from ..extensions import mail

def _send_async_email(app, msg):
    with app.app_context():
        try:
            current_app.logger.info(f"[mail] Sending email to: {msg.recipients}")
            mail.send(msg)
            current_app.logger.info("[mail] Sent OK")
        except Exception as e:
            current_app.logger.exception(f"[mail] Send failed: {e}")

def send_email(subject, recipients, template_name, context=None, html_template=None):
    app = current_app._get_current_object()
    context = context or {}
    try:
        body = render_template(f"email/{template_name}.txt", **context)
    except Exception as e:
        current_app.logger.exception(f"[mail] Template render error: {e}")
        body = ""

    msg = Message(subject=subject,
                  recipients=recipients if isinstance(recipients, (list, tuple)) else [recipients],
                  body=body,
                  sender=app.config.get("MAIL_DEFAULT_SENDER"))

    if html_template:
        try:
            msg.html = render_template(f"email/{html_template}.html", **context)
        except Exception as e:
            current_app.logger.exception(f"[mail] HTML template render error: {e}")

    thr = Thread(target=_send_async_email, args=(app, msg))
    thr.daemon = True
    thr.start()
    return thr
