import asyncio
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaAsyncPaginateIdentity(Model):
    __tablename__ = "beta_async_paginate_identity"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_distinct_pagination_metadata():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncPaginateIdentity.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncPaginateIdentity(id=i) for i in (1, 2, 3)])
            async with factory.begin() as session:
                query = AsyncQuery(BetaAsyncPaginateIdentity, session)
                result = await query.paginate_models(per_page=2, descending=True)
                assert [row.id for row in result["data"]] == [3, 2]
                assert result["total"] == 3
                assert result["last_page"] == 2
                assert result["has_more"] is True
                resource = await query.resource_page_models(page=2, per_page=2, fields=["id"], descending=True)
                assert resource["data"] == [{"id": 1}]
        finally:
            await engine.dispose()
    asyncio.run(exercise())
