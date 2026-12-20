import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_conditional_aggregate import conditional_counts as counts
class Row(Model):
    __tablename__='b57_conditions'
    id:Mapped[int]=mapped_column(primary_key=True)
    active:Mapped[bool]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,a in enumerate([True,True,False],1):Row.create(s,id=i,active=a)
        yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return counts(q,{'active':Row.active.is_(True),'inactive':Row.active.is_(False)},**kw)

def test_contract_1(q):
    assert run(q)=={'active':2,'inactive':1}

def test_contract_2(q):
    assert run(q,include_total=True)=={'active':2,'inactive':1,'total':3}

def test_contract_3(q):
    assert run(q.where('active',True),include_total=True)=={'active':2,'inactive':0,'total':2}

def test_contract_4(q):
    assert run(q.where('id',99),include_total=True)=={'active':0,'inactive':0,'total':0}

def test_contract_5(q):
    assert run(q.order_by('id').limit(1),include_total=True)=={'active':1,'inactive':0,'total':1}

def test_contract_6(q):
    with pytest.raises(ValueError):counts(q,{'total':Row.active},include_total=True)

def test_contract_7(q):
    with pytest.raises(ValueError):counts(q,{'x'*64:Row.active})

def test_contract_8(q):
    with pytest.raises(ValueError):counts(q,{'bad label':Row.active})

def test_contract_9(q):
    with pytest.raises(ValueError):counts(q,{})

def test_contract_10(q):
    with pytest.raises(ValueError):run(q,include_total=1)
