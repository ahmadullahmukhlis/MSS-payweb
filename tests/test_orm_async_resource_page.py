import asyncio
import pytest
from sqlalchemy import Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model

class AsyncResourcePageRecord(Model):
    __tablename__="orm_async_resource_page"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    secret:Mapped[str]=mapped_column(String)

def test_resource_page():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(AsyncResourcePageRecord.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                s.add_all([AsyncResourcePageRecord(id=i,secret="private") for i in (3,1,2)])
                await s.flush()
                q=AsyncResourcePageRecord.async_query(s)
                page=await q.resource_page(1,2,fields=["id","secret"])
                assert page=={"data":[{"id":1},{"id":2}],"total":3,"page":1,"per_page":2,"last_page":2,"has_more":True}
                page=await q.resource_page(2,2,fields=["id"])
                assert page["data"]==[{"id":3}]
                assert not page["has_more"]
                with pytest.raises(ValueError):await q.limit(1).resource_page(fields=["id"])
                with pytest.raises(ValueError):await q.resource_page(fields=["unknown"])
        finally:await engine.dispose()
    asyncio.run(run())
