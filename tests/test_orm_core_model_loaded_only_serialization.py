from sqlalchemy import create_engine,event
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
class Item(Model):
    __tablename__="loaded_serialization_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]
    secret:Mapped[str]
def test_serialization_no_lazy_load():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            item=Item(id=1,label="a",secret="hidden")
            s.add(item)
            s.flush()
            s.expire(item,["label"])
            calls=[]
            @event.listens_for(engine,"before_cursor_execute")
            def observe(*args):calls.append(1)
            assert item.to_dict(loaded_only=True)=={"id":1}
            assert item.to_dict(include=iter(["id","secret"]),loaded_only=True)=={"id":1}
            assert calls==[]
            assert item.to_dict(include=["label"])=={"label":"a"}
    finally:engine.dispose()
