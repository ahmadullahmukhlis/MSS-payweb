import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_query_scalar_null_contract import scalar_or_missing as scalar
class B54Scalar(Model):
    __tablename__='b54_scalar'
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[str|None]
@pytest.fixture
def q():
    db=Database('sqlite://');B54Scalar.__table__.create(db.engine)
    with db.transaction() as s:
        B54Scalar.create(s,id=1,value=None);B54Scalar.create(s,id=2,value='x')
        yield B54Scalar.query(s)
    db.engine.dispose()

def test_null(q):
    assert scalar(q.where('id',1),'value')=={'found':True,'value':None}

def test_value(q):
    assert scalar(q.where('id',2),'value')=={'found':True,'value':'x'}

def test_missing(q):
    assert scalar(q.where('id',3),'value')=={'found':False,'value':None}

def test_multiple(q):
    with pytest.raises(ValueError):scalar(q,'value')

def test_zero_limit(q):
    assert not scalar(q.limit(0),'value')['found']

def test_one_limit(q):
    assert scalar(q.order_by('id').limit(1),'value')['found']

def test_descending(q):
    assert scalar(q.order_by('id',descending=True).limit(1),'value')['value']=='x'

def test_two_limit(q):
    with pytest.raises(ValueError):scalar(q.limit(2),'value')

def test_unknown(q):
    with pytest.raises(ValueError):scalar(q,'missing')

def test_invalid_column(q):
    with pytest.raises(ValueError):scalar(q,[])
