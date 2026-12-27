import asyncio
import pytest
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from pyweb.database import Model

class AsyncAdjustment(Model):
    __tablename__="orm_async_numeric_adjustment"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    balance:Mapped[int|None]=mapped_column(Integer,nullable=True)

def test_async_adjustment():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:
                await c.run_sync(AsyncAdjustment.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory() as s:
                with pytest.raises(RuntimeError):
                    await AsyncAdjustment.async_query(s).increment("balance",allowed=("balance",))
            async with factory.begin() as s:
                s.add_all([AsyncAdjustment(id=1,balance=5),AsyncAdjustment(id=2,balance=None)])
                await s.flush()
                q=AsyncAdjustment.async_query(s)
                assert await q.increment("balance",3,allowed=("balance",))==1
                assert await q.where_key(1).value("balance")==8
                assert await q.where_key(1).decrement("balance",2,allowed=("balance",))==1
                assert await q.where_key(1).value("balance")==6
                assert await q.where_key(2).value("balance") is None
                with pytest.raises(ValueError):await q.increment("id",allowed=("id",))
                with pytest.raises(ValueError):await q.increment("balance",True,allowed=("balance",))
                with pytest.raises(ValueError):await q.limit(1).increment("balance",allowed=("balance",))
        finally:await engine.dispose()
    asyncio.run(run())
