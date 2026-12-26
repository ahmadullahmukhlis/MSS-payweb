import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery
from pyweb.database_query_scalar_null_contract import scalar_async_or_missing

class Item(Model):
    __tablename__="async_scalar_null_state"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int|None]

def test_async_scalar_contract():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s,s.begin():
                s.add_all([Item(id=1,value=None),Item(id=2,value=7)])
                await s.flush()
                q=AsyncQuery(Item,s)
                assert await scalar_async_or_missing(q.where_key(1),"value")=={"found":True,"value":None}
                assert await scalar_async_or_missing(q.where_key(3),"value")=={"found":False,"value":None}
                assert await scalar_async_or_missing(q.limit(0),"value")=={"found":False,"value":None}
                with pytest.raises(ValueError):await scalar_async_or_missing(q,"value")
        finally:await engine.dispose()
    asyncio.run(run())
