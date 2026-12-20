import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_grouped_aggregation import grouped_summary
class Row(Model):
    __tablename__='b58_grouped'
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]
    amount:Mapped[int|None]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,(c,a) in enumerate([('a',3),('a',None),('b',9)],1):Row.create(s,id=i,category=c,amount=a)
        yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return grouped_summary(q,'category','amount',**kw)

def test_contract_1(q):
    assert run(q)==[{'group':'a','count':2,'sum':3},{'group':'b','count':1,'sum':9}]

def test_contract_2(q):
    assert run(q,include_non_null=True)[0]['non_null']==1

def test_contract_3(q):
    assert run(q.where('id',2),include_non_null=True)==[{'group':'a','count':1,'sum':None,'non_null':0}]

def test_contract_4(q):
    assert run(q.where('id',99))==[]

def test_contract_5(q):
    assert run(q.order_by('id',descending=True).limit(1))==[{'group':'b','count':1,'sum':9}]

def test_contract_6(q):
    assert run(q.limit(0))==[]

def test_contract_7(q):
    with pytest.raises(ValueError):run(q,limit=1)

def test_contract_8(q):
    with pytest.raises(ValueError):run(q,limit=True)

def test_contract_9(q):
    with pytest.raises(ValueError):run(q,include_non_null=1)

def test_contract_10(q):
    with pytest.raises(ValueError):grouped_summary(q,[],'amount')
