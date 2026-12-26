import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.cursor_async_pagination import AsyncCursorPaginator
from test_dec26u_async_cursor_traversal import Item,scenario

class Hidden(Model):
    __tablename__="dec26ag_hidden_cursor"
    __hidden__=("rank",)
    id:Mapped[int]=mapped_column(primary_key=True)
    rank:Mapped[int]
    secret:Mapped[int]

class HiddenKey(Model):
    __tablename__="dec26ag_hidden_cursor_key"
    __hidden__=("id",)
    id:Mapped[int]=mapped_column(primary_key=True)
    rank:Mapped[int]

def test_hidden_sort():
    p=AsyncCursorPaginator(b"k"*32)
    for name in ("rank","secret"):
        with pytest.raises(ValueError,match="hidden"):p.sort_fields(Hidden,[(name,"asc")])

def test_hidden_tiebreaker():
    with pytest.raises(ValueError,match="hidden"):AsyncCursorPaginator(b"k"*32).sort_fields(HiddenKey,[("rank","asc")])

def test_sort_inventory():
    p=AsyncCursorPaginator(b"k"*32)
    assert p.sort_fields(Hidden,[("id","desc")])==(("id","desc"),)

def test_legacy_cursor_invalid():
    async def check(p,s,f,o):
        old=p.signer.sign_for("async-sorted-cursor-v1",["old",False,[1]])
        with pytest.raises(ValueError):await p.page(Item,s,*f,cursor=old,**o)
    scenario(check)

def test_projection_inventory():
    p=AsyncCursorPaginator(b"k"*32)
    assert p.projection_fields(Item,["id","owner"])==("id","owner")
    with pytest.raises(ValueError):p.projection_fields(Item,["secret"])

def test_authorization_sort():
    async def check(p,s,f,o):
        with pytest.raises(PermissionError):await p.authorized_projection(Item,s,*f,fields=["owner"],actor="a",authorize=lambda a,b,m,op,n:op=="read",**o)
    scenario(check)

def test_authorization_projection():
    async def check(p,s,f,o):
        async def allow(a,b,m,op,n):return n=="id"
        row=await p.authorized_projection(Item,s,*f,fields=["id"],actor="a",authorize=allow,**o)
        assert row["data"]==[{"id":1},{"id":2}]
    scenario(check)

def test_projected_pages():
    async def check(p,s,f,o):
        assert [len(row["data"]) async for row in p.projected_pages(Item,s,*f,fields=["id"],**o)]==[2,2,2]
    scenario(check)

def test_collect():
    async def check(p,s,f,o):
        assert await p.projected_collect(Item,s,*f,fields=["id"],**o)==[{"id":i} for i in range(1,7)]
    scenario(check)

def test_policy_rechecked():
    async def check(p,s,f,o):
        allowed=[True]
        pages=p.authorized_projected_pages(Item,s,*f,fields=["id"],actor="a",authorize=lambda *args:allowed[0],**o)
        try:
            assert (await anext(pages))["data"]==[{"id":1},{"id":2}]
            allowed[0]=False
            with pytest.raises(PermissionError):await anext(pages)
        finally:await pages.aclose()
    scenario(check)
