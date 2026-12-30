"""Application factory. Run with: uvicorn --factory reflens.main:create_app"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from reflens.api.v1 import api_router
from reflens.api.v1.health import router as health_router
from reflens.config import Settings, get_settings
from reflens.core.errors import register_exception_handlers
from reflens.core.logging import setup_logging
from reflens.core.middleware import REQUEST_ID_HEADER, RequestContextMiddleware
from reflens.db.session import create_engine, create_sessionmaker


# There is deliberately no module-level `app = create_app()`: that would read settings at
# import time, so merely importing the package (tests, Alembic, tooling) would crash without
# a complete .env. Uvicorn calls this factory instead (`--factory`).
def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings if settings is not None else get_settings()

    # Startup/shutdown. Connections are created here from the app's settings, not at import.
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        setup_logging(app_settings.log_level, json_output=app_settings.log_json)
        engine = create_engine(app_settings)
        app.state.engine = engine
        app.state.sessionmaker = create_sessionmaker(engine)
        try:
            yield
        finally:
            await engine.dispose()

    # Interactive docs expose the whole API surface; keep them out of production.
    docs_enabled = app_settings.environment != "prod"
    app = FastAPI(
        title="reflens-api",
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.settings = app_settings

    # The middleware added last runs first, so CORS wraps the request-ID middleware.
    app.add_middleware(RequestContextMiddleware)
    if app_settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=app_settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=[REQUEST_ID_HEADER],
        )

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")
    # Same probes at the root for container health checks, hidden from the API docs.
    app.include_router(health_router, include_in_schema=False)
    return app
