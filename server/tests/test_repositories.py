"""BaseRepository behaviour, exercised through UserRepository. Needs the test database."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reflens.models.user import User
from reflens.repositories.user import UserRepository


async def add_user(repository: UserRepository, email: str = "repo@example.com") -> User:
    return await repository.add(User(email=email, hashed_password="not-a-real-hash"))


async def test_add_and_get(db_session: AsyncSession) -> None:
    repository = UserRepository(db_session)
    user = await add_user(repository)
    # Server-generated values are loaded by the flush, without a lazy load.
    assert user.created_at is not None
    assert await repository.get(user.id) is user


async def test_list_pages_do_not_overlap(db_session: AsyncSession) -> None:
    repository = UserRepository(db_session)
    for i in range(3):
        await add_user(repository, f"user{i}@example.com")
    first = await repository.list(limit=2, offset=0)
    second = await repository.list(limit=2, offset=2)
    assert len(first) == 2
    assert len(second) == 1
    assert {user.id for user in first}.isdisjoint({user.id for user in second})


async def test_update(db_session: AsyncSession) -> None:
    repository = UserRepository(db_session)
    user = await add_user(repository)
    updated = await repository.update(user, {"is_active": False})
    assert updated.is_active is False
    # Read the column back from the database, not from the in-memory object.
    stored = await db_session.scalar(select(User.is_active).where(User.id == user.id))
    assert stored is False


async def test_update_rejects_unknown_columns(db_session: AsyncSession) -> None:
    repository = UserRepository(db_session)
    user = await add_user(repository)
    with pytest.raises(ValueError, match="has no column"):
        await repository.update(user, {"is_activ": False})


async def test_delete(db_session: AsyncSession) -> None:
    repository = UserRepository(db_session)
    user = await add_user(repository)
    await repository.delete(user)
    assert await repository.get(user.id) is None
