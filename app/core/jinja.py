"""Jinja2 filtreleri ve şablon context işlemcileri."""
from __future__ import annotations

import hashlib
from datetime import datetime

import arrow
from flask import Flask, request, session
from flask_login import current_user


def register_template_helpers(app: Flask, get_locale) -> None:
    @app.context_processor
    def inject_global_vars():
        unread_count = 0
        if current_user.is_authenticated:
            unread_count = current_user.unread_notification_count()
        return dict(
            unread_notification_count=unread_count,
            current_year=datetime.now().year,
        )

    def hashlib_md5(s: str) -> str:
        if not s:
            return ""
        return hashlib.md5(s.encode("utf-8")).hexdigest()

    def timestamp_to_pretty_date(ts: float) -> str:
        return arrow.get(ts).humanize(locale=get_locale())

    app.jinja_env.filters["hashlib_md5"] = hashlib_md5
    app.jinja_env.filters["timestamp_to_pretty_date"] = timestamp_to_pretty_date
