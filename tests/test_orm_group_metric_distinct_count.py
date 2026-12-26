from types import SimpleNamespace
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_grouped_aggregate import aggregate_metric_records,aggregate_metric_totals
import pytest

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="group_distinct_metric"
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]
    value:Mapped[int|None]

def test_distinct_metric():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(tenant=1,value=v) for v in [1,1,2,None]]+[Item(tenant=2,value=9)])
        session.flush()
        query=SimpleNamespace(model=Item,session=session,_select=lambda:select(Item).where(Item.tenant==1))
        metrics={"unique_values":("count_distinct","value"),"total":("count",None)}
        rows=aggregate_metric_records(query,["tenant"],metrics)
        assert rows==({"tenant":1,"unique_values":2,"total":4},)
        with pytest.raises(ValueError):aggregate_metric_totals(rows,metrics)
    engine.dispose()
