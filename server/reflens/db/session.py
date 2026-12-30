"""Async engine and sessions, created in the app lifespan (never at import time)."""

import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from reflens.config import Settings


def create_engine(settings: Settings, url: str | None = None) -> AsyncEngine:
    connect_args: dict[str, Any] = {}
    if settings.db_disable_prepared_statements:
        # Supabase's transaction pooler (PgBouncer, port 6543) gives each transaction a
        # possibly different server connection, so prepared statements can't be reused.
        # All three are needed: asyncpg's statement cache, SQLAlchemy's prepared-statement
        # cache, and unique statement names (otherwise "prepared statement ... already exists").
        connect_args = {
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
            "prepared_statement_name_func": lambda: f"__asyncpg_{uuid.uuid4()}__",
        }
    # pool_pre_ping: test pooled connections before use, so a restarted database or a dropped
    # idle connection costs a reconnect instead of a failed request.
    return create_async_engine(
        url or settings.database_url, pool_pre_ping=True, connect_args=connect_args
    )


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False: after a service commits, the route still reads the object to
    # build the response; expired attributes would need a lazy load, which fails in async.
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. No auto-commit: services commit their own writes."""
    sessionmaker: async_sessionmaker[AsyncSession] = request.app.state.sessionmaker
    async with sessionmaker() as session:  # closing rolls back anything left uncommitted
        yield session
