"""Shared FastAPI dependencies. Routes use the `...Dep` aliases, not these functions."""

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from reflens.config import Settings
from reflens.core.errors import UnauthorizedError
from reflens.core.security import InvalidTokenError, decode_access_token
from reflens.db.session import get_session
from reflens.models.user import User
from reflens.repositories.user import UserRepository
from reflens.services.auth import AuthService


def get_app_settings(request: Request) -> Settings:
    # The app's own settings (set by create_app), so tests can inject theirs.
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@dataclass(frozen=True)
class Pagination:
    page: int
    size: int

    @property
    def limit(self) -> int:
        return self.size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def get_pagination(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagination:
    return Pagination(page=page, size=size)


PaginationDep = Annotated[Pagination, Depends(get_pagination)]

# auto_error=False: FastAPI's built-in 401 would bypass our error shape, so we raise our own.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    session: SessionDep,
    settings: SettingsDep,
) -> User:
    if token is None:
        raise UnauthorizedError()
    try:
        subject = decode_access_token(
            token,
            secret_key=settings.secret_key.get_secret_value(),
            algorithm=settings.jwt_algorithm,
        )
        user_id = uuid.UUID(subject)
    except (InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError("Invalid or expired token") from exc
    user = await UserRepository(session).get(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Invalid or expired token")
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_auth_service(session: SessionDep, settings: SettingsDep) -> AuthService:
    return AuthService(session, settings)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
