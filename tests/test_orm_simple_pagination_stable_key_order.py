import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model,Query

class Item(Model):
    __tablename__="stable_simple_page"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    rank:Mapped[int]

def test_stable_simple_page():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Item(tenant=t,id=i,rank=1) for t,i in [(2,1),(1,2),(1,1)]])
            s.flush()
            q=Item.query(s).order_by("rank")
            assert [(v.tenant,v.id) for v in q.simple_page(1,2)["data"]]==[(1,1),(1,2)]
            assert [(v.tenant,v.id) for v in q.simple_page(2,2)["data"]]==[(2,1)]
            with pytest.raises(ValueError):Query(Item,s,q.statement.fetch(1)).simple_page()
    finally:engine.dispose()
