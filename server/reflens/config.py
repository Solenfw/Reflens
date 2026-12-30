"""Application settings, read from environment variables and `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The project folder, found from this file's location rather than the current directory, so
# .env is found however the app is started (an IDE, another folder, a test runner).
# In the Docker image the package sits in site-packages with no .env next to it; a missing
# env file is ignored and compose supplies the variables instead.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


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
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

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

    secret_key: SecretStr
    access_token_expire_minutes: int = 30
    jwt_algorithm: str = "HS256"

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def _normalize_database_url(cls, value: str | None) -> str | None:
        return normalize_database_url(value) if value else value


class MissingSettingsError(RuntimeError):
    """Required settings are missing. The message names them and where .env was looked for."""


def load_settings(env_file: Path | None = ENV_FILE) -> Settings:
    try:
        # Required values come from the environment at runtime, which pyright can't see, so it
        # reports missing constructor arguments (and `_env_file` isn't in pydantic's signature).
        return Settings(_env_file=env_file)  # pyright: ignore[reportCallIssue]
    except ValidationError as exc:
        missing = [
            str(error["loc"][0]).upper() for error in exc.errors() if error["type"] == "missing"
        ]
        if not missing:
            raise
        found = "found" if env_file is not None and env_file.exists() else "not found"
        # A clear message instead of pydantic's generic "Field required" error.
        raise MissingSettingsError(
            f"Missing required settings: {', '.join(missing)}. Set them as environment "
            f"variables or in {env_file} ({found}); see .env.example."
        ) from exc


@lru_cache
def get_settings() -> Settings:
    return load_settings()
