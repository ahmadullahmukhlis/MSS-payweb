import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_union_records import union_records as union
class Row(Model):
    __tablename__='b58_union'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,n in enumerate(['a','a','b'],1):Row.create(s,id=i,name=n,secret='x')
        yield Row.query(s)
    d.engine.dispose()

def test_contract_1(q):
    assert sorted(x['name'] for x in union(q,q,'name'))==['a','b']

def test_contract_2(q):
    assert len(union(q,q,'name',distinct=False))==6

def test_contract_3(q):
    assert union(q.order_by('id').limit(1),q.order_by('id').limit(1),'name')==[{'name':'a'}]

def test_contract_4(q):
    assert union(q.order_by('id',descending=True).limit(1),q.limit(0),'name')==[{'name':'b'}]

def test_contract_5(q):
    assert union(q.limit(0),q.limit(0),'name')==[]

def test_contract_6(q):
    with pytest.raises(ValueError):union(q,q,'name',max_rows=1)

def test_contract_7(q):
    with pytest.raises(ValueError):union(q,q,'name','name')

def test_contract_8(q):
    with pytest.raises(ValueError):union(q,q,'secret')

def test_contract_9(q):
    with pytest.raises(ValueError):union(q,q,'name',distinct=1)

def test_contract_10(q):
    with pytest.raises(ValueError):union(q,q,[])
