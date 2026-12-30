"""Version 1 of the API. Add a v2 package only when a breaking change needs it."""

from fastapi import APIRouter

from reflens.api.v1 import auth, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
