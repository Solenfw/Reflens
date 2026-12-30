"""Every error uses the shared shape: {"error": {"code", "message", "details", "request_id"}}."""

from typing import Any

import pytest
from fastapi import APIRouter, FastAPI
from httpx import AsyncClient

from reflens.core.errors import NotFoundError


@pytest.fixture(autouse=True)
def error_routes(app: FastAPI) -> None:
    """Temporary routes that fail in each way we handle."""
    router = APIRouter(prefix="/test-errors")

    @router.get("/not-found")
    async def not_found() -> None:
        raise NotFoundError("Widget not found")

    @router.get("/validation")
    async def validation(limit: int) -> dict[str, int]:
        return {"limit": limit}

    @router.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal detail")

    app.include_router(router)


def assert_error_shape(body: dict[str, Any], code: str) -> dict[str, Any]:
    assert set(body) == {"error"}
    error = body["error"]
    assert set(error) == {"code", "message", "details", "request_id"}
    assert error["code"] == code
    assert error["message"]
    assert error["request_id"]
    return error


async def test_app_error(client: AsyncClient) -> None:
    response = await client.get("/test-errors/not-found")
    assert response.status_code == 404
    error = assert_error_shape(response.json(), "not_found")
    assert error["message"] == "Widget not found"
    assert error["request_id"] == response.headers["X-Request-ID"]


async def test_unknown_route_uses_error_shape(client: AsyncClient) -> None:
    response = await client.get("/no-such-route")
    assert response.status_code == 404
    assert_error_shape(response.json(), "not_found")


async def test_validation_error(client: AsyncClient) -> None:
    response = await client.get("/test-errors/validation", params={"limit": "abc"})
    assert response.status_code == 422
    error = assert_error_shape(response.json(), "validation_error")
    assert error["details"][0]["loc"] == ["query", "limit"]


async def test_unhandled_error_hides_details(client: AsyncClient) -> None:
    response = await client.get("/test-errors/crash", headers={"X-Request-ID": "crash-1"})
    assert response.status_code == 500
    error = assert_error_shape(response.json(), "internal_error")
    assert error["request_id"] == "crash-1"
    assert response.headers["X-Request-ID"] == "crash-1"
    assert "secret internal detail" not in response.text
    assert "Traceback" not in response.text
