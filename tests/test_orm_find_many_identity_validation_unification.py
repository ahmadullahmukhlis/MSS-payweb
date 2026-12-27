import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
class Item(Model):
    __tablename__="find_many_strict_selection"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_find_many():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Item(id=1),Item(id=2)])
            s.flush()
            q=Item.query(s)
            assert [r.id for r in q.find_many([2])]==[2]
            assert q.find_many([])==[]
            with pytest.raises(ValueError):q.find_many([None])
            with pytest.raises(ValueError):q.find_many([1]*501)
    finally:engine.dispose()
