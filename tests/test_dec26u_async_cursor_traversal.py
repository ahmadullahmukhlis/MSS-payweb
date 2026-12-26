import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.database_async_session import async_database_factory,async_transaction
from pyweb.cursor_async_pagination import AsyncCursorPaginator

class Item(Model):
    __tablename__="dec26u_cursor_traversal_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[str]
    secret:Mapped[str]

def scenario(check):
    pytest.importorskip("aiosqlite")
    async def main():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(lambda db:Item.__table__.create(db))
            async with async_transaction(async_database_factory(engine)) as s:
                s.add_all([Item(id=i,owner="a" if i<7 else "b",secret="private") for i in range(1,8)])
                await s.flush()
                p=AsyncCursorPaginator(b"k"*32)
                await check(p,s,(Item.owner=="a",),dict(scope="a",order=[("id","asc")],per_page=2))
        finally:await engine.dispose()
    asyncio.run(main())

def test_forward_collect():
    async def check(p,s,f,o):
        assert await p.collect(Item,s,*f,project=lambda r:r.id,**o)==list(range(1,7))
    scenario(check)

def test_backward_collect():
    async def check(p,s,f,o):
        a=await p.page(Item,s,*f,**o)
        b=await p.page(Item,s,*f,cursor=a["next_cursor"],**o)
        c=await p.page(Item,s,*f,cursor=b["next_cursor"],**o)
        assert await p.collect(Item,s,*f,backward=True,cursor=c["previous_cursor"],project=lambda r:r.id,**o)==[4,3,2,1]
    scenario(check)

def test_direction_required():
    async def check(p,s,f,o):
        a=await p.page(Item,s,*f,**o)
        with pytest.raises(ValueError):await p.collect(Item,s,*f,backward=True,cursor=a["next_cursor"],**o)
    scenario(check)

def test_cursor_length_budget():
    async def check(p,s,f,o):
        with pytest.raises(ValueError):await p.collect(Item,s,*f,cursor="x"*4097,**o)
    scenario(check)

def test_record_budget():
    async def check(p,s,f,o):
        with pytest.raises(ValueError,match="Row budget"):await p.collect(Item,s,*f,maximum=3,**o)
    scenario(check)

def test_page_ids():
    async def check(p,s,f,o):assert (await p.page_ids(Item,s,*f,**o))["data"]==[1,2]
    scenario(check)

def test_project_fields():
    async def check(p,s,f,o):
        assert (await p.project_fields(Item,s,*f,fields=["id","owner"],**o))["data"]==[{"id":1,"owner":"a"},{"id":2,"owner":"a"}]
        with pytest.raises(ValueError):await p.project_fields(Item,s,*f,fields=["secret"],**o)
    scenario(check)

def test_first_and_exists():
    async def check(p,s,f,o):
        opts={k:v for k,v in o.items() if k!="per_page"}
        assert await p.first_item(Item,s,*f,project=lambda r:r.id,**opts)==1
        assert await p.has_items(Item,s,*f,**opts)
        assert not await p.has_items(Item,s,Item.id==99,**opts)
    scenario(check)

def test_authorization():
    async def check(p,s,f,o):
        async def deny(actor,scope):return False
        with pytest.raises(PermissionError):await p.authorized_page(Item,s,*f,actor="a",authorize=deny,**o)
        assert (await p.authorized_page(Item,s,*f,actor="a",authorize=lambda a,b:a==b,project=lambda r:r.id,**o))["data"]==[1,2]
    scenario(check)

def test_repeated_position_rejected():
    async def check(p,s,f,o):
        a=await p.page(Item,s,*f,**o)
        async def stuck(*args,**kwargs):return a
        p.page=stuck
        with pytest.raises(RuntimeError,match="progress"):await p.collect(Item,s,*f,cursor=a["next_cursor"],**o)
    scenario(check)
