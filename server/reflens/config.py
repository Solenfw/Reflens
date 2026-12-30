"""Application settings, read from environment variables and `.env`."""

from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from dotenv import load_dotenv
from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

env_file = load_dotenv()  # read .env if present, but don't fail if it's missing


def normalize_database_url(url: str) -> str:
    """Point a plain Postgres URL (e.g. a Supabase connection string) at the asyncpg driver."""
    parts = urlsplit(url)
    scheme = parts.scheme
    if scheme in ("postgres", "postgresql"):
        scheme = "postgresql+asyncpg"
    # asyncpg has no `sslmode` parameter; the same option is called `ssl`.
    pairs = parse_qsl(parts.query)
    query = urlencode([("ssl" if key == "sslmode" else key, value) for key, value in pairs])
    return urlunsplit(parts._replace(scheme=scheme, query=query))


class Settings(BaseSettings):
    # Fields without a default are required: the app refuses to start if one is missing.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["dev", "test", "prod"] = "dev"
    log_level: str = "INFO"
    log_json: bool = False
    # List values are read from the environment as JSON: CORS_ORIGINS='["http://localhost:3000"]'
    cors_origins: list[str] = []
    # Uvicorn reads WEB_CONCURRENCY itself; it's declared here so the setting is documented.
    web_concurrency: int = 1

    database_url: str
    # Supabase's transaction pooler (port 6543) can't use prepared statements.
    db_disable_prepared_statements: bool = False
    # Optional separate URL for Alembic (e.g. a direct connection instead of a pooler).
    migration_database_url: str | None = None

    secret_key: SecretStr = SecretStr("secret_key")
    access_token_expire_minutes: int = 30
    jwt_algorithm: str = "HS256"

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def _normalize_database_url(cls, value: str | None) -> str | None:
        return normalize_database_url(value) if value else value


@lru_cache
def get_settings() -> Settings:
    # Required values come from the environment at runtime, which pyright can't see, so it
    # would report the constructor call as missing arguments.
    return Settings()  # pyright: ignore[reportCallIssue]
