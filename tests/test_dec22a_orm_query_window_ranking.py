import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace as N
from pyweb.orm_query_window_ranking import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="window_dec22a"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[str]
    amount:Mapped[int]
@pytest.fixture
def q():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add_all([Item(id=1,group="a",amount=2),Item(id=2,group="a",amount=3),Item(id=3,group="b",amount=4)]);s.flush()
        yield N(model=Item,session=s,_select=lambda:select(Item))
    e.dispose()
O={"fields":["id","group","amount"],"order_by":["id"],"partition_by":["group"]}
def test_fields(q):
    with pytest.raises(ValueError):window_fields(q,["secret"],["id"],[])
def test_base(q):assert "amount" in window_base(q,**O).c
def test_statement(q):assert "row_number" in str(window_statement(q,**O))
def test_records(q):
    with pytest.raises(ValueError):window_records(q,max_rows=1,**O)
def test_number(q):assert [r["window_value"] for r in window_row_numbers(q,**O)]==[1,2,1]
def test_total(q):assert [r["window_value"] for r in window_running_totals(q,value_field="amount",**O)]==[2,5,4]
def test_count(q):assert [r["window_value"] for r in window_running_counts(q,**O)]==[1,2,1]
def test_lag(q):assert [r["window_value"] for r in window_lag(q,value_field="amount",**O)]==[None,2,None]
def test_lead(q):assert [r["window_value"] for r in window_lead(q,value_field="amount",**O)]==[3,None,None]
def test_top(q):assert [r["id"] for r in window_top_n(q,n=1,**O)]==[1,3]
