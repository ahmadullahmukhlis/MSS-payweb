import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.orm_query_window_ranking import window_records
class Item(Model):
    __tablename__="window_ntile_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    cohort:Mapped[int]
def test_ntile():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Item(id=i,cohort=1) for i in range(1,6)])
            s.flush()
            q=Item.query(s)
            options={"fields":["id","cohort"],"order_by":["id"],"partition_by":["cohort"],"kind":"ntile"}
            assert [r["window_value"] for r in window_records(q,**options,buckets=2)]==[1,1,1,2,2]
            with pytest.raises(ValueError):window_records(q,**options,buckets=True)
    finally:engine.dispose()
