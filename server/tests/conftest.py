"""Shared fixtures. Needs no .env: every setting is passed explicitly below.

Database tests use a real Postgres at TEST_DATABASE_URL (`make test-db` starts one) and are
skipped when it isn't set.
"""

import os
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from reflens.config import Settings, normalize_database_url
from reflens.db.session import get_session
from reflens.main import create_app
from reflens.models import Base

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def settings() -> Settings:
    # _env_file=None: ignore any local .env. Pydantic's generated signature (what pyright
    # sees) doesn't list this settings-only argument, hence the ignore.
    return Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]
        environment="test",
        # A placeholder still lets the app start: the engine connects lazily.
        database_url=TEST_DATABASE_URL or "postgresql+asyncpg://test:test@localhost:1/test",
        secret_key=SecretStr("test-secret-key-at-least-32-bytes-long!"),
    )


@pytest.fixture
async def app(settings: Settings) -> AsyncIterator[FastAPI]:
    application = create_app(settings)
    # httpx's ASGITransport doesn't run the lifespan; without this, app.state stays empty.
    async with application.router.lifespan_context(application):
        yield application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    # raise_app_exceptions=False: Starlette re-raises unhandled errors after sending the 500
    # response; without this flag the 500 test would get the exception instead of the response.
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client


@pytest.fixture(scope="session")
async def db_engine() -> AsyncIterator[AsyncEngine]:
    if TEST_DATABASE_URL is None:
        pytest.skip("TEST_DATABASE_URL is not set (start a database with `make test-db`)")
    engine = create_async_engine(normalize_database_url(TEST_DATABASE_URL))
    # Tables come from the models here; the Alembic migrations are checked separately.
    async with engine.begin() as conn:
        # The migrations enable pgvector; create_all doesn't, and vector columns need it.
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine: AsyncEngine, app: FastAPI) -> AsyncIterator[AsyncSession]:
    # Each test runs inside one transaction that is rolled back afterwards, so nothing leaks
    # between tests. Services still call commit(): with "create_savepoint" the session only
    # releases a SAVEPOINT inside that outer transaction.
    async with db_engine.connect() as conn:
        transaction = await conn.begin()
        session = AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        app.dependency_overrides[get_session] = lambda: session
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest.fixture
async def auth_headers(client: AsyncClient, db_session: AsyncSession) -> dict[str, str]:
    """Register a user and return an Authorization header for it."""
    credentials = {"email": "user@example.com", "password": "correct-horse-battery"}
    response = await client.post("/api/v1/auth/register", json=credentials)
    assert response.status_code == 201, response.text
    # The OAuth2 password form calls the email field `username`.
    form = {"username": credentials["email"], "password": credentials["password"]}
    response = await client.post("/api/v1/auth/login", data=form)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
