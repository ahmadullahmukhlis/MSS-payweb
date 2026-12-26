import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.database_async_session import async_database_factory, async_transaction
from pyweb.orm_async_query import async_query

class Product(Model):
    __tablename__="dec26n_async_products"
    id:Mapped[int]=mapped_column(primary_key=True)
    price:Mapped[int]
    note:Mapped[str|None]

def scenario(callback):
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(lambda c: Product.__table__.create(c))
            async with async_transaction(async_database_factory(engine)) as session:
                session.add_all([Product(id=1,price=10,note=None),Product(id=2,price=20,note="x"),Product(id=3,price=30,note="y")])
                await session.flush()
                await callback(async_query(Product,session))
        finally:await engine.dispose()
    asyncio.run(run())

@pytest.mark.parametrize("method,args,expected",[
    ("where_in",("id",[1,3]),[1,3]),
    ("where_not_in",("id",[1,3]),[2]),
    ("where_null",("note",),[1]),
    ("where_not_null",("note",),[2,3]),
    ("where_between",("price",10,20),[1,2]),
])
def test_filters(method,args,expected):
    async def check(q):
        assert await getattr(q,method)(*args).order("id").pluck("id")==expected
    scenario(check)

def test_exists():
    async def check(q):
        assert await q.exists()
        assert not await q.where_equal(id=9).exists()
    scenario(check)

def test_sole():
    async def check(q):
        assert (await q.where_equal(id=2).sole()).price==20
        with pytest.raises(ValueError):await q.sole()
    scenario(check)

def test_pluck_budget():
    async def check(q):
        with pytest.raises(ValueError):await q.pluck("id",maximum=2)
    scenario(check)

def test_projection():
    async def check(q):
        assert await q.where_equal(id=1).select_fields("price","note")==[{"price":10,"note":None}]
    scenario(check)

def test_aggregate():
    async def check(q):
        assert await q.where_between("price",10,20).aggregate("price","sum")==30
        assert await q.aggregate("price","avg")==20
    scenario(check)
