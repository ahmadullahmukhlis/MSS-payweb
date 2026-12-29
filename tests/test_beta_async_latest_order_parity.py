import asyncio
from datetime import datetime
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaAsyncOrderRecord(Model):
    __tablename__ = "beta_async_order_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime]


def test_latest_and_oldest_replace_previous_order():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncOrderRecord.__table__.create)
            async with factory.begin() as session:
                session.add_all([
                    BetaAsyncOrderRecord(id=1, created_at=datetime(2025, 1, 1)),
                    BetaAsyncOrderRecord(id=2, created_at=datetime(2026, 1, 1)),
                ])
            async with factory() as session:
                query = BetaAsyncOrderRecord.async_query(session).order("id")
                assert (await query.latest().first()).id == 2
                assert (await query.order("id", descending=True).oldest().first()).id == 1
                assert (await query.first()).id == 1
        finally:
            await engine.dispose()
    asyncio.run(run())
