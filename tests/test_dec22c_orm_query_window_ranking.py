import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from sqlalchemy import create_engine,select
from types import SimpleNamespace as N
from pyweb.orm_query_window_ranking import *
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="ranking_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[str]
F=["id","group"];O=["id"];P=["group"]
@pytest.fixture
def q():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add_all([Row(id=1,group="a"),Row(id=2,group="a"),Row(id=3,group="b")]);s.commit()
        yield N(model=Row,session=s,_select=lambda:select(Row))
    e.dispose()
def test_fields():assert ranking_fields(Row,F,O,P)[0]==tuple(F)
def test_statement(q):assert "OVER" in str(ranking_statement(q,F,O,P))
def test_top(q):assert "WHERE" in str(ranking_top_statement(q,F,O,P))
def test_records(q):assert {r["id"] for r in ranking_top_records(q,F,O,P)}=={1,3}
def test_groups():assert ("a",) in ranking_group_records([{"group":"a"}],P)
def test_unique():assert ranking_require_unique([{"group":"a","row_rank":1}],P)
def test_auth(q):
    with pytest.raises(PermissionError):ranking_authorized(q,F,O,P,actor=None,authorize=lambda *_:True)
def test_report(q):assert ranking_top_report(q,F,O,P)["partitions"]==2
def test_counts():assert ranking_rank_counts([{"row_rank":1}])=={1:1}
def test_filter():assert ranking_rank_filter([{"row_rank":1}],2,3)==()
