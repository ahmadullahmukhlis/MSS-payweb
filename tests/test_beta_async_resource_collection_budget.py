import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaAsyncResourceBudgetRecord(Model):
    __tablename__ = "beta_async_resource_budget_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_async_resource_budget_and_empty_projection_validation():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncResourceBudgetRecord.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncResourceBudgetRecord(id=i) for i in range(1, 1002)])
            async with factory() as session:
                query = BetaAsyncResourceBudgetRecord.async_query(session).order("id")
                assert await query.limit(2).resource_rows(fields=["id"]) == [{"id": 1}, {"id": 2}]
                with pytest.raises(ValueError, match="Invalid field selection"):
                    await query.limit(0).resource_rows(fields=["unknown"])
                with pytest.raises(ValueError, match="serialization budget exceeded"):
                    await query.resource_rows(fields=["id"], maximum=1001)
        finally:
            await engine.dispose()
    asyncio.run(run())
