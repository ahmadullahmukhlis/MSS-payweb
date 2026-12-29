import asyncio
import pytest
from sqlalchemy import JSON
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaAsyncPluckRecord(Model):
    __tablename__ = "beta_async_pluck_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    payload: Mapped[list] = mapped_column(JSON)


def test_async_pluck_map_rejects_unhashable_keys():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncPluckRecord.__table__.create)
            async with factory.begin() as session:
                session.add(BetaAsyncPluckRecord(id=1, payload=[1]))
            async with factory() as session:
                query = BetaAsyncPluckRecord.async_query(session)
                assert await query.pluck_map("payload", "id") == {1: [1]}
                with pytest.raises(ValueError, match="Unhashable projection key"):
                    await query.pluck_map("id", "payload")
                assert await query.pluck_map("payload", "id") == {1: [1]}
        finally:
            await engine.dispose()
    asyncio.run(run())
