"""Auth routes: register, log in, and read the current user."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from reflens.api.deps import AuthServiceDep, CurrentUserDep
from reflens.schemas.common import ErrorResponse
from reflens.schemas.user import Token, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email already registered"}},
)
async def register(body: UserCreate, service: AuthServiceDep) -> UserRead:
    user = await service.register(body.email, body.password)
    return UserRead.model_validate(user)


@router.post(
    "/login", responses={401: {"model": ErrorResponse, "description": "Wrong credentials"}}
)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], service: AuthServiceDep
) -> Token:
    # The OAuth2 password flow names the field `username`; we put the email there, which also
    # makes the "Authorize" button in /docs work.
    user = await service.authenticate(form.username, form.password)
    return Token(access_token=service.create_token(user))


@router.get("/me", responses={401: {"model": ErrorResponse, "description": "Not authenticated"}})
async def me(user: CurrentUserDep) -> UserRead:
    return UserRead.model_validate(user)
