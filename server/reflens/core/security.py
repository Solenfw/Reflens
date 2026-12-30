"""Password hashing and JWT helpers.

Pure functions: no FastAPI, no database, no settings lookup. Callers pass the secret, algorithm
and expiry, so these are trivial to test and reuse.
"""

from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from pwdlib import PasswordHash

# Argon2id with pwdlib's recommended parameters. Argon2 is deliberately slow and memory-hard,
# which makes brute-forcing stolen hashes expensive.
_password_hash = PasswordHash.recommended()


class InvalidTokenError(Exception):
    """The token is malformed, expired, wrongly signed, or has no subject."""


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return _password_hash.verify(password, hashed)


@lru_cache(maxsize=1)
def dummy_password_hash() -> str:
    """A real hash to verify against when the user doesn't exist (see AuthService.authenticate)."""
    return hash_password("dummy password for timing")


def create_access_token(
    subject: str, *, secret_key: str, algorithm: str, expires_minutes: int
) -> str:
    now = datetime.now(UTC)
    payload = {"sub": subject, "iat": now, "exp": now + timedelta(minutes=expires_minutes)}
    return jwt.encode(payload, secret_key, algorithm=algorithm)


def decode_access_token(token: str, *, secret_key: str, algorithm: str) -> str:
    """Return the token's subject, or raise InvalidTokenError."""
    try:
        # algorithms=[...] pins the expected algorithm: never trust the one named in the
        # token's own header (that's how "alg: none" attacks work).
        payload = jwt.decode(
            token, secret_key, algorithms=[algorithm], options={"require": ["exp", "sub"]}
        )
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenError(str(exc)) from exc
    return str(payload["sub"])
