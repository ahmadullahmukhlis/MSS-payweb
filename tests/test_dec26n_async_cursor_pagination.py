import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.database_async_session import async_database_factory,async_transaction
from pyweb.cursor_async_pagination import AsyncCursorPaginator

class Row(Model):
    __tablename__="dec26n_cursor_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    rank:Mapped[int]
    owner:Mapped[str]

def scenario(check):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(lambda c:Row.__table__.create(c))
            async with async_transaction(async_database_factory(engine)) as s:
                s.add_all([Row(id=i,rank=i//2,owner="a" if i<5 else "b") for i in range(1,6)])
                await s.flush()
                p=AsyncCursorPaginator(b"k"*32)
                async def page(**options):
                    return await p.page(Row,s,Row.owner=="a",**{"scope":"a","order":[("rank","asc")],"per_page":2,"project":lambda r:r.id,**options})
                await check(p,s,page)
        finally:await engine.dispose()
    asyncio.run(main())

def test_forward():
    async def check(p,s,page):
        a=await page();b=await page(cursor=a["next_cursor"])
        assert a["data"]==[1,2] and b["data"]==[3,4]
        assert b["next_cursor"] is None
    scenario(check)

def test_backward():
    async def check(p,s,page):
        a=await page();b=await page(cursor=a["next_cursor"])
        assert (await page(cursor=b["previous_cursor"]))["data"]==[1,2]
    scenario(check)

def test_descending():
    async def check(p,s,page):assert (await page(order=[("rank","desc")]))["data"]==[4,3]
    scenario(check)

@pytest.mark.parametrize("change",[{"scope":"b"},{"per_page":1},{"order":[("rank","desc")]}])
def test_bound_cursor(change):
    async def check(p,s,page):
        a=await page()
        with pytest.raises(ValueError):await page(cursor=a["next_cursor"],**change)
    scenario(check)

def test_tampering():
    async def check(p,s,page):
        token=(await page())["next_cursor"]
        with pytest.raises(ValueError):await page(cursor=token[:-1]+("0" if token[-1]!="0" else "1"))
    scenario(check)

def test_no_scope():
    async def check(p,s,page):
        with pytest.raises(ValueError):await p.page(Row,s,scope="a",order=[("rank","asc")])
    scenario(check)

def test_async_projection():
    async def check(p,s,page):
        async def project(row):return {"id":row.id}
        assert (await page(project=project))["data"]==[{"id":1},{"id":2}]
    scenario(check)

def test_bounded_pages():
    async def check(p,s,page):
        with pytest.raises(ValueError):
            async for _ in p.pages(Row,s,Row.owner=="a",scope="a",order=[("rank","asc")],per_page=1,maximum_pages=1):pass
    scenario(check)
