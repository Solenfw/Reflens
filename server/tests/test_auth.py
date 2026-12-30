"""Register, log in and read the current user. Needs the test database."""

from typing import Any

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.usefixtures("db_session")

TEST_EMAIL = "user@example.com"
TEST_PASSWORD = "correct-horse-battery"


async def register_user(
    client: AsyncClient, email: str = TEST_EMAIL, password: str = TEST_PASSWORD
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def login(client: AsyncClient, email: str = TEST_EMAIL, password: str = TEST_PASSWORD) -> str:
    # The OAuth2 password form calls the email field `username`.
    response = await client.post(
        "/api/v1/auth/login", data={"username": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


async def test_register(client: AsyncClient) -> None:
    body = await register_user(client, email="New.User@Example.com")
    assert body["email"] == "new.user@example.com"
    assert body["is_active"] is True
    assert "hashed_password" not in body
    assert "password" not in body


async def test_register_duplicate_email(client: AsyncClient) -> None:
    await register_user(client)
    response = await client.post(
        "/api/v1/auth/register", json={"email": TEST_EMAIL.upper(), "password": TEST_PASSWORD}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_login(client: AsyncClient) -> None:
    await register_user(client)
    assert await login(client)


async def test_login_errors_do_not_reveal_which_part_was_wrong(client: AsyncClient) -> None:
    await register_user(client)
    wrong_password = await client.post(
        "/api/v1/auth/login", data={"username": TEST_EMAIL, "password": "wrong-password"}
    )
    unknown_email = await client.post(
        "/api/v1/auth/login", data={"username": "nobody@example.com", "password": TEST_PASSWORD}
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json()["error"]["message"] == unknown_email.json()["error"]["message"]


async def test_me(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == TEST_EMAIL
    assert "hashed_password" not in body


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer not-a-token"}],
    ids=["no-token", "garbage-token"],
)
async def test_me_rejects_missing_or_invalid_token(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    response = await client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_me_rejects_tampered_token(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    token = auth_headers["Authorization"].removeprefix("Bearer ")
    header, payload, signature = token.split(".")
    # Change the first signature character: same claims, invalid signature.
    first = "A" if signature[0] != "A" else "B"
    tampered = f"{header}.{payload}.{first}{signature[1:]}"
    response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tampered}"})
    assert response.status_code == 401
