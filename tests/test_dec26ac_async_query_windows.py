import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.database_async_session import async_database_factory,async_transaction
from pyweb.orm_async_query import async_query

class Item(Model):
    __tablename__="dec26ac_async_query_windows"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]
    amount:Mapped[int]

def scenario(check):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(lambda db:Item.__table__.create(db))
            async with async_transaction(async_database_factory(engine)) as s:
                s.add_all([Item(id=i,label="a" if i<3 else "b",amount=i) for i in range(1,5)])
                await s.flush()
                await check(async_query(Item,s))
        finally:await engine.dispose()
    asyncio.run(main())

def test_preserve_limit():
    async def check(q):
        assert [r.id for r in await q.order("id").limit(1).all()]==[1]
        assert await q.limit(0).first() is None
        assert (await q.order("id").limit(1).sole()).id==1
    scenario(check)

def test_count_and_aggregate():
    async def check(q):
        q=q.order("id",descending=True).limit(2)
        assert await q.count()==2 and await q.aggregate("amount","sum")==7
    scenario(check)

def test_window_reset():
    async def check(q):
        with pytest.raises(ValueError):await q.limit(1).page()
        assert await q.limit(1).offset(2).without_window().count()==4
    scenario(check)

def test_distinct():
    async def check(q):assert await q.distinct_values("label")==["a","b"]
    scenario(check)

def test_group_counts():
    async def check(q):assert await q.count_by("label")==[{"value":"a","count":2},{"value":"b","count":2}]
    scenario(check)

def test_first_fail():
    async def check(q):
        with pytest.raises(LookupError):await q.where_equal(id=99).first_or_fail()
        assert (await q.find_or_fail(2)).id==2
    scenario(check)

def test_chunks():
    async def check(q):
        assert [[r.id for r in rows] async for rows in q.chunks_by_id(size=2)]==[[1,2],[3,4]]
    scenario(check)

def test_lazy_scope():
    async def check(q):assert [r.id async for r in q.where_equal(label="b").lazy_by_id(size=1)]==[3,4]
    scenario(check)

def test_chunk_budget():
    async def check(q):
        with pytest.raises(ValueError):[r async for r in q.lazy_by_id(maximum=2)]
    scenario(check)

def test_authorized_projection():
    async def check(q):
        with pytest.raises(PermissionError):await q.authorized_fields("id","amount",actor="a",authorize=lambda a,m,n:n=="id")
        assert await q.order("id").limit(1).authorized_fields("id",actor="a",authorize=lambda *a:True)==[{"id":1}]
    scenario(check)
