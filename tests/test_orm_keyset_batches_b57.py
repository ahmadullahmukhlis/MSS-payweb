import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_keyset_batches import batches
class Row(Model):
    __tablename__='b57_keysets'
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def s():
    e=create_engine('sqlite://');Row.__table__.create(e)
    with Session(e) as s:
        s.add_all([Row(id=i) for i in range(1,6)]);s.flush();yield s
    e.dispose()
def run(s,**kw):return [[r.id for r in g] for g in batches(Row,s,**kw)]

def test_contract_1(s):
    assert run(s,size=2)==[[1,2],[3,4],[5]]

def test_contract_2(s):
    assert run(s,size=2,descending=True)==[[5,4],[3,2],[1]]

def test_contract_3(s):
    assert run(s,size=2,after=4,descending=True)==[[3,2],[1]]

def test_contract_4(s):
    assert run(s,size=2,after=3)==[[4,5]]

def test_contract_5(s):
    assert run(s,size=2,max_batches=1)==[[1,2]]

def test_contract_6(s):
    assert run(s,size=2,predicates=(Row.id>3,))==[[4,5]]

def test_contract_7(s):
    assert run(s,after=5)==[]

def test_contract_8(s):
    with pytest.raises(ValueError):run(s,size=True)

def test_contract_9(s):
    with pytest.raises(ValueError):run(s,descending=1)

def test_contract_10(s):
    with pytest.raises(ValueError):run(s,max_batches=0)
