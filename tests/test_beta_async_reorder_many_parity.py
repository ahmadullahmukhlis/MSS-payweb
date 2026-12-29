import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaAsyncMultiOrderRecord(Model):
    __tablename__ = "beta_async_multi_order_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    priority: Mapped[int]


def test_async_reorder_many_validates_before_query_and_preserves_order():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncMultiOrderRecord.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncMultiOrderRecord(id=1, priority=1),
                                 BetaAsyncMultiOrderRecord(id=2, priority=2),
                                 BetaAsyncMultiOrderRecord(id=3, priority=2)])
            async with factory() as session:
                query = BetaAsyncMultiOrderRecord.async_query(session).order("id")
                for invalid in ([("id", True), ("id", False)], [([], True)],
                                [("id", 1)], [("id", False)] * 17):
                    with pytest.raises(ValueError):
                        query.reorder_many(invalid)
                ordered = query.reorder_many([("priority", True), ("id", False)])
                assert [row.id for row in await ordered.all()] == [2, 3, 1]
                assert [row.id for row in await query.all()] == [1, 2, 3]
        finally:
            await engine.dispose()
    asyncio.run(run())
