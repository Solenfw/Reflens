"""Liveness, readiness and request-ID tests."""

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from reflens.api.v1.health import check_database


async def test_health(client: AsyncClient) -> None:
    for path in ("/health", "/api/v1/health"):
        response = await client.get(path)
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


async def test_request_id_is_generated(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.headers["X-Request-ID"]


async def test_request_id_is_echoed(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


@pytest.mark.usefixtures("db_engine")  # skipped without TEST_DATABASE_URL
async def test_ready(client: AsyncClient) -> None:
    response = await client.get("/ready")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "ok"
    assert all(status == "ok" for status in body["checks"].values())


async def test_ready_reports_failed_database(app: FastAPI, client: AsyncClient) -> None:
    app.dependency_overrides[check_database] = lambda: False
    response = await client.get("/ready")
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "not_ready"
    assert "database" in error["message"]
    assert error["details"]["checks"]["database"] == "failed"
