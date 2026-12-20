import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_aggregate_summary import summarize
class Row(Model):
    __tablename__='b58_summary'
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int|None]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,v in enumerate([5,15,None],1):Row.create(s,id=i,amount=v)
        yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return summarize(q,'amount',**kw)

def test_contract_1(q):
    assert run(q)=={'rows':3,'non_null':2,'min':5,'max':15,'sum':20}

def test_contract_2(q):
    assert run(q,include_average=True)['average']==10

def test_contract_3(q):
    assert run(q,include_null_count=True)['null_count']==1

def test_contract_4(q):
    assert run(q.where('id',3),include_average=True)['average'] is None

def test_contract_5(q):
    assert run(q.where('id',99),include_null_count=True)['null_count']==0

def test_contract_6(q):
    assert run(q.order_by('id').limit(1))['sum']==5

def test_contract_7(q):
    assert run(q.order_by('id',descending=True).limit(1))['sum'] is None

def test_contract_8(q):
    with pytest.raises(ValueError):run(q,include_average=1)

def test_contract_9(q):
    with pytest.raises(ValueError):run(q,include_null_count=1)

def test_contract_10(q):
    with pytest.raises(ValueError):summarize(q,[])
