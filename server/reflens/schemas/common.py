"""Schemas shared across the API."""

from typing import Any

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any | None = None
    request_id: str


class ErrorResponse(BaseModel):
    """The one error shape every endpoint returns: {"error": {...}}."""

    error: ErrorBody
