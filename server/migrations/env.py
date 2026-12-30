"""Alembic environment: runs migrations through the app's async engine."""

import asyncio
from logging.config import fileConfig
from typing import Any, Literal

from alembic import context
from alembic.autogenerate.api import AutogenContext
from sqlalchemy.engine import Connection

from reflens.config import get_settings
from reflens.db.session import create_engine

# Importing the models package registers every model on Base.metadata, which autogenerate
# compares against the database.
from reflens.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def database_url() -> str:
    # From the app settings (environment / .env), never from alembic.ini, so there is one
    # source of truth and no credentials in a committed file.
    settings = get_settings()
    return settings.migration_database_url or settings.database_url


def render_item(type_: str, obj: Any, autogen_context: AutogenContext) -> str | Literal[False]:
    # Autogenerate writes pgvector column types as `pgvector.sqlalchemy.vector.VECTOR(dim=...)`
    # but doesn't add the import, so the migration would fail with NameError. Add it here.
    if type_ == "type" and type(obj).__module__.startswith("pgvector."):
        autogen_context.imports.add("import pgvector.sqlalchemy")
    return False  # render the item the usual way


def run_migrations_offline() -> None:
    """`alembic upgrade --sql`: emit SQL instead of connecting."""
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection, target_metadata=target_metadata, render_item=render_item
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    # Same engine factory as the app, so the Supabase pooler settings apply here too.
    engine = create_engine(get_settings(), url=database_url())
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
