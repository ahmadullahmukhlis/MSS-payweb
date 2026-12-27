import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class Item(Model):
    __tablename__="async_multi_metric_core"
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int|None]
    secret:Mapped[str]

def test_async_metrics():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s,s.begin():
                s.add_all([Item(id=i,amount=v,secret="x") for i,v in enumerate([2,2,4,None],1)])
                await s.flush()
                q=AsyncQuery(Item,s)
                metrics={"total":("amount","sum"),"distinct":("amount","count_distinct"),"count":("amount","count")}
                assert await q.aggregate_many(metrics)=={"total":8,"distinct":2,"count":3}
                assert await q.order("id").limit(2).aggregate_many(metrics)=={"total":4,"distinct":1,"count":2}
                with pytest.raises(ValueError):await q.aggregate_many({"private":("secret","count")})
        finally:await engine.dispose()
    asyncio.run(run())
