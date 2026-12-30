"""Registration and login."""

import asyncio

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from reflens.config import Settings
from reflens.core.errors import ConflictError, UnauthorizedError
from reflens.core.security import (
    create_access_token,
    dummy_password_hash,
    hash_password,
    verify_password,
)
from reflens.models.user import User
from reflens.repositories.user import UserRepository

# One message for unknown email and wrong password, so responses don't reveal which emails exist.
INVALID_CREDENTIALS = "Incorrect email or password"


def normalize_email(email: str) -> str:
    return email.strip().lower()


class AuthService:
    """Owns the transaction for its writes: commits at the end of `register`."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)

    async def register(self, email: str, password: str) -> User:
        email = normalize_email(email)
        if await self.users.get_by_email(email) is not None:
            raise ConflictError("Email already registered")
        # Argon2 takes tens of milliseconds of CPU on purpose; in a thread it doesn't block
        # the event loop (and every other request) meanwhile.
        hashed = await asyncio.to_thread(hash_password, password)
        try:
            user = await self.users.add(User(email=email, hashed_password=hashed))
            await self.session.commit()
        except IntegrityError as exc:
            # Two concurrent registrations can both pass the check above; the unique index
            # decides, and the loser gets the same 409 instead of a 500.
            await self.session.rollback()
            raise ConflictError("Email already registered") from exc
        return user

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.users.get_by_email(normalize_email(email))
        if user is None:
            # Verify against a dummy hash anyway, so an unknown email takes as long as a wrong
            # password and response times don't reveal which emails exist.
            await asyncio.to_thread(verify_password, password, dummy_password_hash())
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not await asyncio.to_thread(verify_password, password, user.hashed_password):
            raise UnauthorizedError(INVALID_CREDENTIALS)
        if not user.is_active:
            raise UnauthorizedError(INVALID_CREDENTIALS)
        return user

    def create_token(self, user: User) -> str:
        return create_access_token(
            str(user.id),
            secret_key=self.settings.secret_key.get_secret_value(),
            algorithm=self.settings.jwt_algorithm,
            expires_minutes=self.settings.access_token_expire_minutes,
        )
