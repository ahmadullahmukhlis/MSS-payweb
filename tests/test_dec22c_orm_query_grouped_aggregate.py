import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from sqlalchemy import create_engine,select
from types import SimpleNamespace as N
from pyweb.orm_query_grouped_aggregate import *
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="metrics_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]
    amount:Mapped[int]
G=["category"];M={"total":("sum","amount")}
@pytest.fixture
def q():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        s.add_all([Row(category="a",amount=2),Row(category="a",amount=3)]);s.commit()
        yield N(model=Row,session=s,_select=lambda:select(Row))
    e.dispose()
def test_specs():assert aggregate_metric_specs(Row,G,M)[0]==("category",)
def test_statement(q):assert "GROUP BY" in str(aggregate_metric_statement(q,G,M))
def test_records(q):assert aggregate_metric_records(q,G,M)==({"category":"a","total":5},)
def test_threshold(q):assert aggregate_metric_threshold(q,G,M,"total",6)==()
def test_index():assert ("a",) in aggregate_metric_index([{"category":"a"}],G)
def test_totals():assert aggregate_metric_totals([{"total":3}],M)=={"total":3}
def test_report(q):assert aggregate_metric_report(q,G,M)["groups"]==1
def test_auth(q):
    with pytest.raises(PermissionError):aggregate_metric_authorized(q,G,M,actor=None,authorize=lambda *_:True)
def test_select():assert aggregate_metric_select([{"total":1},{"total":2}],"total",maximum=1)==({"total":2},)
def test_changes():assert aggregate_metric_changes([{"category":"a","total":2}],[{"category":"a","total":3}],G,"total")=={("a",):1}
