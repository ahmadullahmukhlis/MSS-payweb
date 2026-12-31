import asyncio

import pytest
from sqlalchemy import ForeignKey, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaChunkParent(Model):
    __tablename__ = "beta_chunk_parents"
    id: Mapped[int] = mapped_column(primary_key=True)


class BetaChunkChild(Model):
    __tablename__ = "beta_chunk_children"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_chunk_parents.id"))


def test_joined_async_chunks_use_distinct_parent_identities():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as connection:
                await connection.run_sync(BetaChunkParent.__table__.create)
                await connection.run_sync(BetaChunkChild.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaChunkParent(id=i) for i in range(1, 4)])
                await session.flush()
                session.add_all([BetaChunkChild(parent_id=i) for i in (1, 1, 1, 2, 3, 3)])
            async with factory.begin() as session:
                statement = select(BetaChunkParent).join(BetaChunkChild)
                query = AsyncQuery(BetaChunkParent, session, statement)
                pages = [[row.id for row in page] async for page in query.chunks_by_id(size=2)]
                assert pages == [[1, 2], [3]]
                with pytest.raises(ValueError, match="Row budget exceeded"):
                    async for _ in query.chunks_by_id(size=2, maximum=2):
                        pass
        finally:
            await engine.dispose()
    asyncio.run(exercise())
