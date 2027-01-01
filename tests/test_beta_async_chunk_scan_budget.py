import asyncio
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaScanItem(Model):
    __tablename__ = "beta_scan_item"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_chunk_scan_budget_counts_selected_identities():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaScanItem.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaScanItem(id=i) for i in (1, 2, 3)])
            async with factory.begin() as session:
                query = AsyncQuery(BetaScanItem, session)
                with pytest.raises(ValueError, match="Row budget exceeded"):
                    async for _ in query.chunks_by_id(size=2, maximum=2):
                        pass
        finally:
            await engine.dispose()
    asyncio.run(exercise())
