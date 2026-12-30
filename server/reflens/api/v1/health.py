"""Liveness and readiness probes.

/health: the process is up (no dependencies checked); restart the container if it fails.
/ready:  the dependencies answer; stop sending traffic while it fails.
"""

import asyncio
import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text

from reflens.core.errors import AppError

router = APIRouter(tags=["health"])

logger = logging.getLogger(__name__)

# A probe that hangs is worse than one that fails: give each check a hard limit.
CHECK_TIMEOUT_SECONDS = 2


class NotReadyError(AppError):
    status_code = 503
    code = "not_ready"
    message = "Service not ready"


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# Each check is its own dependency and reports instead of raising, so a test can override
# one check (app.dependency_overrides) without touching the others.
async def check_database(request: Request) -> bool:
    try:
        async with (
            asyncio.timeout(CHECK_TIMEOUT_SECONDS),
            request.app.state.engine.connect() as conn,
        ):
            await conn.execute(text("SELECT 1"))
    except Exception:
        logger.warning("Readiness check failed: database", exc_info=True)
        return False
    return True


@router.get("/ready", responses={503: {"description": "A dependency is down"}})
async def ready(
    database_ok: Annotated[bool, Depends(check_database)],
) -> dict[str, Any]:
    checks: dict[str, str] = {}
    checks["database"] = "ok" if database_ok else "failed"
    failed = [name for name, status in checks.items() if status != "ok"]
    if failed:
        raise NotReadyError(f"Not ready: {', '.join(failed)}", details={"checks": checks})
    return {"status": "ok", "checks": checks}
