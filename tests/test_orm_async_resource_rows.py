import asyncio
import pytest
from sqlalchemy import Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model

class AsyncResourceRow(Model):
    __tablename__="orm_async_resource_row"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String)
    secret:Mapped[str]=mapped_column(String)

def test_async_resource_rows():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(AsyncResourceRow.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                s.add_all([AsyncResourceRow(id=1,name="one",secret="x"),AsyncResourceRow(id=2,name="two",secret="y")])
                await s.flush()
                q=AsyncResourceRow.async_query(s).order("id")
                assert await q.resource_rows(fields=["id","name","secret"])==[{"id":1,"name":"one"},{"id":2,"name":"two"}]
                assert await q.where_key(2).resource_rows(fields=["name"])==[{"name":"two"}]
                with pytest.raises(ValueError):await q.resource_rows(fields=["unknown"])
                with pytest.raises(ValueError):await q.resource_rows(fields=["id"],maximum=1)
        finally:await engine.dispose()
    asyncio.run(run())
