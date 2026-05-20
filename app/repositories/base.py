"""Repository tabanı — veri erişim katmanı."""
from __future__ import annotations

from flask_sqlalchemy import SQLAlchemy
from flask_sqlalchemy.session import Session


class BaseRepository:
    def __init__(self, db: SQLAlchemy) -> None:
        self._db = db

    @property
    def session(self) -> Session:
        return self._db.session
