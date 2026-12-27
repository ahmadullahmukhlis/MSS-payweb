import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class Item(Model):
    __tablename__="async_composite_membership"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)

def test_composite_membership():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s,s.begin():
                s.add_all([Item(tenant=1,id=1),Item(tenant=2,id=1)])
                await s.flush()
                q=AsyncQuery(Item,s)
                assert [r.tenant for r in await q.find_many([(1,1)])]==[1]
                assert [r.tenant for r in await q.where_keys_not([(1,1)]).all()]==[2]
                assert await q.find_many([])==[]
                assert await q.where_keys_not([]).count()==2
                with pytest.raises(ValueError):q.where_keys([(1,None)])
        finally:await engine.dispose()
    asyncio.run(run())
