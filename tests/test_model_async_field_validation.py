import asyncio
import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_column_validation import model_validate_async_authorized

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_policy_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_policy():
    async def authorize(actor,key,value):return actor=="owner" and key=="name"
    options={"allowed":["name"],"authorize":authorize}
    assert asyncio.run(model_validate_async_authorized(Item,{"name":"MSS"},actor="owner",**options))=={"name":"MSS"}
    with pytest.raises(PermissionError):
        asyncio.run(model_validate_async_authorized(Item,{"name":"MSS"},actor="guest",**options))
    with pytest.raises(ValueError):
        asyncio.run(model_validate_async_authorized(Item,{"id":1},actor="owner",**options))
