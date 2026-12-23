import pytest
from sqlalchemy import create_engine,Integer
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model,Query
from pyweb.orm_scoped_aggregate_summary import *
class Dec23FSummaryItem(Model):
    __tablename__="dec23f_summary_item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    amount:Mapped[int|None]=mapped_column(Integer,nullable=True)
@pytest.fixture
def query():
    e=create_engine("sqlite://");Dec23FSummaryItem.__table__.create(e)
    with Session(e) as s,s.begin():
        s.add_all([Dec23FSummaryItem(id=1,amount=2),Dec23FSummaryItem(id=2,amount=4),Dec23FSummaryItem(id=3,amount=None)]);s.flush()
        yield Query(Dec23FSummaryItem,s)
    e.dispose()
def test_columns(query):
    assert summary_columns(query,["amount"])==("amount",)
def test_statement(query):
    assert len(summary_statement(query,["amount"]).selected_columns)==6
def test_summary(query):
    assert summarize_columns(query,["amount"])["amount"]=={"rows":3,"non_null":2,"null_count":1,"min":2,"max":4,"sum":6,"average":3}
def test_null(query):
    assert summarize_null_ratios(query,["amount"])["amount"]==1/3
def test_coverage(query):
    assert summarize_non_null_coverage(query,["amount"])["amount"]==2/3
def test_defaults(query):
    assert summarize_sum_defaults(query.where("id",99),["amount"])=={"amount":0}
def test_ranges(query):
    assert summarize_ranges(query,["amount"])=={"amount":(2,4)}
def test_require(query):
    with pytest.raises(ValueError): summarize_require_coverage(query,{"amount":.9})
def test_authorize(query):
    with pytest.raises(PermissionError): summarize_authorized(query,["amount"],actor="u",authorize=lambda *a:False)
def test_compare(query):
    assert summary_compare(summarize_columns(query,["amount"]),summarize_columns(query.where("id",1),["amount"]))["amount"]["sum_delta"]==-4
