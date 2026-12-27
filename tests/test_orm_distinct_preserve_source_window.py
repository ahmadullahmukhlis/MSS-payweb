from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
class Item(Model):
    __tablename__="distinct_window_values"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int]
def test_distinct_window():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Item(id=i,value=v) for i,v in enumerate([4,4,1],1)])
            s.flush()
            q=Item.query(s).order_by("id")
            assert q.limit(2).distinct_values("value")==[4]
            assert q.limit(0).distinct_values("value")==[]
            assert q.distinct_values("value")==[1,4]
    finally:engine.dispose()
