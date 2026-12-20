import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_distinct_count import distinct_count as count
class Row(Model):
    __tablename__='b57_distinct'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str|None]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,n in enumerate(['a','a','b',None],1):Row.create(s,id=i,name=n)
        yield Row.query(s)
    d.engine.dispose()

def test_contract_1(q):
    assert count(q,'name')==2

def test_contract_2(q):
    assert count(q,'name',include_null=True)==3

def test_contract_3(q):
    assert count(q.where('id',4),'name')==0

def test_contract_4(q):
    assert count(q.where('id',4),'name',include_null=True)==1

def test_contract_5(q):
    assert count(q.where('id',99),'name')==0

def test_contract_6(q):
    assert count(q.order_by('id').limit(2),'name')==1

def test_contract_7(q):
    assert count(q.order_by('id',descending=True).limit(2),'name',include_null=True)==2

def test_contract_8(q):
    assert count(q.order_by('id').limit(1),'name')==1

def test_contract_9(q):
    with pytest.raises(ValueError):count(q,'name',include_null=1)

def test_contract_10(q):
    with pytest.raises(ValueError):count(q,[])
