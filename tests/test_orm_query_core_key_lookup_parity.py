import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Item(Model):
    __tablename__="core_key_lookup_contract"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str|None]

def test_core_lookup_and_mapped_filters():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add(Item(tenant=1,id=2,label=None))
            s.flush()
            assert Item.find(s,(1,2)).tenant==1
            assert Item.query(s).where_null("label").count()==1
            for key in (1,(1,None),(1,2,3)):
                with pytest.raises(ValueError):Item.find(s,key)
            for operation in (lambda q:q.where("query",1),lambda q:q.where_in("query",[1]),lambda q:q.where_null("query")):
                with pytest.raises(ValueError):operation(Item.query(s))
    finally:engine.dispose()
