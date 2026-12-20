import pytest
from itertools import repeat
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_distinct_counts_by_field import distinct_counts as count
class Row(Model):
    __tablename__='b58_distinct_fields'
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str|None]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,v in enumerate(['a','a','b',None],1):Row.create(s,id=i,label=v)
        yield Row.query(s)
    d.engine.dispose()

def test_contract_1(q):
    assert count(q,['id','label'])=={'id':4,'label':2}

def test_contract_2(q):
    assert count(q,['label'],include_null=True)=={'label':3}

def test_contract_3(q):
    assert count(q.where('id',4),['label'],include_null=True)=={'label':1}

def test_contract_4(q):
    assert count(q.where('id',99),['label'],include_null=True)=={'label':0}

def test_contract_5(q):
    assert count(q.order_by('id').limit(2),['label'])=={'label':1}

def test_contract_6(q):
    assert count(q.order_by('id',descending=True).limit(2),['label'],include_null=True)=={'label':2}

def test_contract_7(q):
    with pytest.raises(ValueError):count(q,['label','label'])

def test_contract_8(q):
    with pytest.raises(ValueError):count(q,'label')

def test_contract_9(q):
    with pytest.raises(ValueError):count(q,repeat('label'))

def test_contract_10(q):
    with pytest.raises(ValueError):count(q,['label'],include_null=1)
