import asyncio
import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_explicit_column_updates import patch_async_authorized

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_patch_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    quantity:Mapped[int]

def test_preflight():
    item=Item(name="old",quantity=1)
    async def authorize(actor,key,value):return key=="name"
    with pytest.raises(PermissionError):
        asyncio.run(patch_async_authorized(item,{"name":"new","quantity":2},actor="owner",authorize=authorize,allowed=["name","quantity"]))
    assert item.name=="old" and item.quantity==1
    assert asyncio.run(patch_async_authorized(item,{"name":"new"},actor="owner",authorize=authorize,allowed=["name"])) is item
    assert item.name=="new"
