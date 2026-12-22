import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace as N
from pyweb.orm_query_distinct_values import *
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="distinct_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]
@pytest.fixture
def q():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add_all([Row(category="a"),Row(category="a")]);s.commit()
        yield N(model=Row,session=s,_select=lambda:select(Row))
    e.dispose()
def test_projection():assert len(distinct_projection(N(model=Row),["category"]))==1
def test_stmt(q):assert "DISTINCT" in str(distinct_scoped_statement(q,["category"]))
def test_rows(q):assert distinct_scoped_records(q,["category"])==({"category":"a"},)
def test_count(q):assert distinct_scoped_count(q,["category"])==1
def test_nonnull(q):assert len(distinct_nonnull_records(q,["category"]))==1
def test_cardinality(q):
    with pytest.raises(ValueError):distinct_require_cardinality(q,["category"],0)
def test_auth(q):
    with pytest.raises(PermissionError):distinct_scoped_authorized(q,["category"],actor=None,authorize=lambda *_:True)
def test_inventory():assert distinct_tuple_inventory([{"a":1}],["a"])==((1,),)
def test_diff():assert distinct_inventory_diff([], [{"a":1}],["a"])["added"]==((1,),)
def test_report(q):assert distinct_scoped_report(q,["category"])["count"]==1
