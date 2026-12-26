import asyncio
import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_update_field_snapshot import audit_async_snapshot_action

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="audit_async_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]

def test_async_snapshot():
    item=Item(name="old",secret="private")
    async def action(model):
        model.name="new"
        return 42
    result=asyncio.run(audit_async_snapshot_action(item,["name"],action))
    assert result=={"result":42,"changes":{"name":{"previous_known":True,"previous":"old","current":"new"}}}
    with pytest.raises(ValueError):asyncio.run(audit_async_snapshot_action(item,["secret"],action))
