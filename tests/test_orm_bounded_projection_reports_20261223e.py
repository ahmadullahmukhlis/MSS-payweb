import pytest
from sqlalchemy import Integer,String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb import query_projections as m
class ProjectionExample20261223(Model):
    __tablename__='projection_example_20261223'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    group:Mapped[str]=mapped_column(String(20))
    amount:Mapped[int]=mapped_column(Integer)
@pytest.fixture
def q():
    engine=create_engine('sqlite://')
    ProjectionExample20261223.__table__.create(engine)
    with Session(engine) as s:
        s.add_all([ProjectionExample20261223(id=i,group='a' if i<3 else 'b',amount=i*10) for i in range(1,4)]);s.commit()
        yield ProjectionExample20261223.query(s).order_by('id')
    engine.dispose()

def test_projection_fields(q):
    assert len(m.projection_fields(q,['id','amount']))==2

def test_project_bounded(q):
    with pytest.raises(ValueError):m.project_bounded(q,'id',maximum=2)

def test_project_first(q):
    assert m.project_first(q,'id')=={'id':1}

def test_project_sole(q):
    assert m.project_sole(q.where('id',1),'amount')=={'amount':10}

def test_project_index(q):
    assert m.project_index(q,'id','amount')[2]=={'amount':20}

def test_project_column_values(q):
    assert m.project_column_values(q,'amount')==(10,20,30)

def test_project_unique_values(q):
    assert m.project_unique_values(q,'group')==('a','b')

def test_grouped_summary(q):
    assert next(r for r in m.grouped_summary(q,'group','amount') if r['key']=='a')['sum']==30

def test_projection_null_report(q):
    assert m.projection_null_report(q,'id')['id']=={'nonnull':3,'null':0}

def test_project_map(q):
    assert m.project_map(q,['amount'],lambda row:row['amount']*2)==(20,40,60)
