import asyncio
import pytest
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pyweb.database import Model

class CompositionRecord(Model):
    __tablename__="orm_async_composition_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    category:Mapped[str]=mapped_column(String)
    amount:Mapped[int]=mapped_column(Integer)
    @classmethod
    def scope_positive(cls,q):
        return q.where(cls.amount>0)

def test_async_composition():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(CompositionRecord.__table__.create)
            factory=async_sessionmaker(engine,expire_on_commit=False)
            async with factory.begin() as s:
                s.add_all([CompositionRecord(id=1,category="a",amount=1),CompositionRecord(id=2,category="a",amount=2),CompositionRecord(id=3,category="b",amount=0)])
                await s.flush()
                q=CompositionRecord.async_query(s)
                assert await q.when(True,lambda x:x.where_equal(category="a")).count()==2
                assert await q.unless(False,lambda x:x.where_equal(category="b")).count()==1
                assert await q.scope("positive").count()==2
                assert await q.where_column("id","=","amount").count()==2
                assert await q.count_distinct_rows(["category"])==2
                assert await q.group_aggregate("category","amount","sum")=={"a":3,"b":0}
                assert {r["category"] for r in await q.distinct_rows(["category"])}=={"a","b"}
                page=await q.order("id").paginate(1,2)
                assert page["total"]==3 and page["has_more"]
                assert await q.where_equal(id=1).bulk_update({"amount":5},allowed=["amount"])==1
                assert await q.where_equal(id=3).bulk_delete()==1
                assert await q.count()==2
        finally:
            await engine.dispose()
    asyncio.run(run())
