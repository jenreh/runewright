"""Lets the command ``alembic`` work with these revisions. Servers don't use it."""

from alembic import context
from appkit_apps.standalone import configure_standalone
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from runewright_app.plugin import plugin

database = configure_standalone(plugin).app.database
with create_engine(database.url, poolclass=NullPool).connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
