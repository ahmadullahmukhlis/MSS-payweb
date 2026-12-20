import pytest
from itertools import repeat
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_query_projection_budget import project
class B54Projection(Model):
    __tablename__='b54_projection'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
@pytest.fixture
def q():
    db=Database('sqlite://');B54Projection.__table__.create(db.engine)
    with db.transaction() as s:
        B54Projection.create(s,id=1,name='a');B54Projection.create(s,id=2,name='b')
        yield B54Projection.query(s).order_by('id')
    db.engine.dispose()

def test_projection(q):
    assert project(q,['id','name'])==[{'id':1,'name':'a'},{'id':2,'name':'b'}]

def test_filter(q):
    assert project(q.where('id',2),['name'])==[{'name':'b'}]

def test_one_limit(q):
    assert project(q.limit(1),['id'],max_rows=1)==[{'id':1}]

def test_zero_limit(q):
    assert project(q.limit(0),['id'])==[]

def test_row_budget(q):
    with pytest.raises(ValueError):project(q,['id'],max_rows=1)

def test_exact(q):
    assert len(project(q,['id'],max_rows=2))==2

def test_column_order(q):
    assert list(project(q.limit(1),['name','id'])[0])==['name','id']

def test_unknown(q):
    with pytest.raises(ValueError):project(q,['missing'])

def test_duplicate(q):
    with pytest.raises(ValueError):project(q,['id','id'])

def test_infinite(q):
    with pytest.raises(ValueError):project(q,repeat('id'))
