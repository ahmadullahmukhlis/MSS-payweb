import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_window_ranking import window_records

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="moving_window_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int]

def test_moving_windows():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(id=i,amount=v) for i,v in enumerate([2,4,8],1)])
        session.flush()
        query=SimpleNamespace(model=Item,session=session,_select=lambda:select(Item))
        options=dict(fields=["id","amount"],order_by=["id"],value_field="amount",preceding=1)
        assert [r["window_value"] for r in window_records(query,kind="moving_avg",**options)]==[2,3,6]
        assert [r["window_value"] for r in window_records(query,kind="moving_sum",**options)]==[2,6,12]
        with pytest.raises(ValueError):window_records(query,kind="moving_avg",**{**options,"preceding":True})
    engine.dispose()
