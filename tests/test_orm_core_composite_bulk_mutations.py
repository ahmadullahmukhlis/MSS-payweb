from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Item(Model):
    __tablename__="core_bulk_composite_items"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]

def test_composite_bulk_mutations():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s,s.begin():
            s.add_all([Item(tenant=1,id=1,label="a"),Item(tenant=2,id=1,label="b")])
            s.flush()
            q=Item.query(s).where("tenant",1)
            assert q.bulk_update({"label":"new"},allowed=["label"])==1
            assert Item.find(s,(2,1)).label=="b"
            assert q.bulk_delete(force=True)==1
            assert Item.find(s,(1,1)) is None
            assert Item.find(s,(2,1)).label=="b"
    finally:engine.dispose()
