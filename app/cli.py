"""Flask CLI komutları: `flask --app run:app init-db`"""
from __future__ import annotations

import click
from flask.cli import with_appcontext

from .extensions import db


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Veritabanı tablolarını oluşturur."""
    db.create_all()
    from .core.database import ensure_database_schema
    ensure_database_schema()
    click.echo("Veritabanı hazır.")


def register_commands(app):
    app.cli.add_command(init_db_command)
