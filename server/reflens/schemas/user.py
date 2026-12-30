"""User and token schemas. Naming: <Model>Create for input, <Model>Read for output."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    """Fields shared by the input and output schemas."""

    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRead(UserBase):
    """What the API returns for a user. Deliberately has no password field."""

    # from_attributes: build it straight from a SQLAlchemy model (UserRead.model_validate(user)).
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
