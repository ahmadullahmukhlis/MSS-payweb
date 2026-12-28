import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.model_tools import fill,observe

class Item(Model):
    __tablename__="observer_sync_cast_item"
    __fillable__=("name",)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_async_cast_not_assigned(monkeypatch):
    async def cast(value):return value
    monkeypatch.setattr(Item,"__casts__",{"name":cast},raising=False)
    item=Item(name="old")
    with pytest.raises(TypeError):fill(item,{"name":"new"})
    assert item.name=="old"

def test_async_observer_aborts_flush():
    class Observer:
        async def before_insert(self,target,connection):pass
    with pytest.raises(TypeError, match="before_insert must be synchronous"):
        observe(Item,Observer())

    class RuntimeObserver:
        def before_insert(self,target,connection):
            async def work():pass
            return work()
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    remove=observe(Item,RuntimeObserver())
    try:
        with Session(engine) as s:
            s.add(Item(name="a"))
            with pytest.raises(TypeError, match="synchronous callback"):s.flush()
            s.rollback()
            assert Item.query(s).count()==0
    finally:
        remove()
        engine.dispose()
