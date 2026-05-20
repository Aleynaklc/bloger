"""Geliştirme ortamı için hafif şema senkronizasyonu."""
from __future__ import annotations

from sqlalchemy import inspect, text

from ..extensions import db

SCHEMA_PATCHES = [
    ("users", "bio", "VARCHAR(250)"),
    ("users", "twitter_url", "VARCHAR(255)"),
    ("users", "instagram_url", "VARCHAR(255)"),
    ("users", "youtube_url", "VARCHAR(255)"),
    ("users", "linkedin_url", "VARCHAR(255)"),
    ("posts", "project_status", "VARCHAR(20) DEFAULT 'idea'"),
]


def ensure_database_schema() -> None:
    from flask import current_app

    inspector = inspect(db.engine)
    existing_tables = set(inspector.get_table_names())

    for table, column, col_type in SCHEMA_PATCHES:
        if table not in existing_tables:
            continue
        existing_cols = {c["name"] for c in inspector.get_columns(table)}
        if column in existing_cols:
            continue
        db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
        current_app.logger.info("DB patch: added %s.%s", table, column)

    db.session.commit()
