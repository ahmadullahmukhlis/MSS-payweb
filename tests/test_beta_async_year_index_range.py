import asyncio
from datetime import date, datetime
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaAsyncYearRangeRecord(Model):
    __tablename__ = "beta_async_year_range_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    day: Mapped[date]
    stamp: Mapped[datetime]


def test_year_range_preserves_calendar_boundaries():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncYearRangeRecord.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncYearRangeRecord(id=1, day=date(2026,12,31), stamp=datetime(2026,12,31,23,59,59)),
                                 BetaAsyncYearRangeRecord(id=2, day=date(2027,1,1), stamp=datetime(2027,1,1)),
                                 BetaAsyncYearRangeRecord(id=3, day=date.max, stamp=datetime.max)])
            async with factory() as session:
                query = BetaAsyncYearRangeRecord.async_query(session)
                for name in ("day", "stamp"):
                    assert [row.id for row in await query.where_year(name,2026).all()] == [1]
                    assert [row.id for row in await query.where_year(name,9999).all()] == [3]
                with pytest.raises(ValueError):
                    query.where_year("day", True)
                with pytest.raises(TypeError):
                    query.where_year("id",2026)
        finally:
            await engine.dispose()
    asyncio.run(run())
