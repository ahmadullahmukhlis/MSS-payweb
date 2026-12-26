import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.database_async_session import async_database_factory,async_transaction
from pyweb.orm_async_query import async_query

class Item(Model):
    __tablename__="dec26t_async_query_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    note:Mapped[str|None]
    extra:Mapped[str|None]
    secret:Mapped[str]

def scenario(callback):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(lambda db:Item.__table__.create(db))
            async with async_transaction(async_database_factory(engine)) as s:
                s.add_all([Item(id=1,name="A%tail",note=None,extra=None,secret="x"),Item(id=2,name="alpha",note="x",extra=None,secret="y"),Item(id=3,name="beta",note="x",extra="z",secret="z")])
                await s.flush()
                await callback(async_query(Item,s))
        finally:await engine.dispose()
    asyncio.run(main())

@pytest.mark.parametrize("method,args,expected",[
    ("where_not_equal",("id",2),[1,3]),
    ("where_not_between",("id",1,2),[3]),
    ("where_contains",("name","%"),[1]),
    ("where_starts_with",("name","A%"),[1]),
    ("where_ends_with",("name","tail"),[1]),
    ("where_null_all",(["note","extra"],),[1]),
    ("where_null_any",(["note","extra"],),[1,2]),
])
def test_filters(method,args,expected):
    async def check(q):assert await getattr(q,method)(*args).order("id").pluck("id")==expected
    scenario(check)

def test_where_any():
    async def check(q):assert await q.where_any(Item.id==1,Item.id==3).order("id").pluck("id")==[1,3]
    scenario(check)

def test_reorder():
    async def check(q):assert await q.order("id").reorder("id",descending=True).pluck("id")==[3,2,1]
    scenario(check)

def test_stream_projection():
    async def check(q):
        assert [r async for r in q.order("id").stream_fields("id")]==[{"id":1},{"id":2},{"id":3}]
        with pytest.raises(ValueError):[r async for r in q.stream_fields("secret")]
        with pytest.raises(ValueError):[r async for r in q.stream_fields("id",maximum=1)]
    scenario(check)
