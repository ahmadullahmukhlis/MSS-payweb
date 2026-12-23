import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, Mapped, mapped_column
from pyweb.database import Model
from pyweb import orm_scoped_grouped_aggregation as m
class GroupWidget20261223(Model):
    __tablename__="group_widget_20261223"
    id: Mapped[int]=mapped_column(primary_key=True)
    team: Mapped[str]
    kind: Mapped[str]
    amount: Mapped[int|None]
@pytest.fixture
def query():
    e=create_engine("sqlite://")
    GroupWidget20261223.__table__.create(e)
    with Session(e) as s:
        s.add_all([GroupWidget20261223(team="A",kind="x",amount=2),GroupWidget20261223(team="A",kind="x",amount=3),GroupWidget20261223(team="B",kind="y",amount=None)])
        s.flush()
        yield GroupWidget20261223.query(s)
    e.dispose()

from sqlalchemy import select

def test_group_fields(query):
    assert m.group_fields(query,['team','kind'])==('team','kind')

def test_metric_spec(query):
    with pytest.raises(ValueError): m.metric_spec(query,{'x':('sum','missing')})

def test_metric_expression(query):
    stmt=query._select().subquery()
    assert query.session.scalar(select(m.metric_expression(stmt,'nulls','amount')).select_from(stmt))==1

def test_group_metric_statement(query):
    assert len(query.session.execute(m.group_metric_statement(query,['team'],{'n':('count',None)})).all())==2

def test_group_metrics(query):
    assert m.group_metrics(query,['team'],{'total':('sum','amount')})[0]['total']==5

def test_group_counts(query):
    assert m.group_counts(query,['team'])[0]['row_count']==2

def test_group_distinct_counts(query):
    assert m.group_distinct_counts(query,['team'],'kind')[0]['distinct_count']==1

def test_group_null_counts(query):
    assert m.group_null_counts(query,['team'],'amount')[1]['null_count']==1

def test_group_average(query):
    assert m.group_average(query,['team'],'amount')[0]['average']==2.5

def test_group_having_count(query):
    assert len(m.group_having_count(query,['team'],2))==1
