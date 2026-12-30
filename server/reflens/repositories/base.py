"""Generic async repository. Database access only: it flushes, never commits."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reflens.db.base import Base


class BaseRepository[ModelT: Base]:
    """Subclasses set `model` and add domain-specific queries (e.g. get_by_email)."""

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, id: uuid.UUID) -> ModelT | None:
        return await self.session.get(self.model, id)

    async def list(self, *, limit: int = 20, offset: int = 0) -> Sequence[ModelT]:
        # Order by primary key so pages are stable and don't overlap.
        statement = (
            select(self.model)
            .order_by(*self.model.__mapper__.primary_key)
            .limit(limit)
            .offset(offset)
        )
        return (await self.session.scalars(statement)).all()

    async def add(self, obj: ModelT) -> ModelT:
        self.session.add(obj)
        # flush sends the INSERT inside the current transaction (so constraint errors surface
        # here); the service decides when to commit.
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def delete(self, obj: ModelT) -> None:
        await self.session.delete(obj)
        await self.session.flush()

    async def update(self, id: uuid.UUID, **kwargs) -> ModelT | None:
        obj = await self.get(id)
        if not obj:
            return None
        for key, item in kwargs.items():
            setattr(obj, key, item)

        await self.session.flush()
        await self.session.refresh(obj)
        return obj
