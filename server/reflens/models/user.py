"""User accounts."""

from sqlalchemy import String, true
from sqlalchemy.orm import Mapped, mapped_column

from reflens.db.base import Base
from reflens.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    # Stored lowercase (AuthService normalises it), so the unique index is case-insensitive
    # in practice.
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())
