import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_existence_contract import require_record as require
class Row(Model):
    __tablename__='b58_scope_member'
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,o in [(1,1),(2,1),(3,2)]:Row.create(s,id=i,owner=o)
        yield Row.query(s)
    d.engine.dispose()

def test_contract_1(q):
    assert require(q,1).id==1

def test_contract_2(q):
    assert require(q,(2,)).id==2

def test_contract_3(q):
    with pytest.raises(LookupError):require(q.where('owner',2),1)

def test_contract_4(q):
    with pytest.raises(LookupError):require(q,99)

def test_contract_5(q):
    assert require(q.order_by('id').limit(1),1).id==1

def test_contract_6(q):
    with pytest.raises(LookupError):require(q.order_by('id').limit(1),2)

def test_contract_7(q):
    assert require(q.order_by('id',descending=True).limit(1),3).id==3

def test_contract_8(q):
    with pytest.raises(LookupError):require(q.limit(0),1)

def test_contract_9(q):
    with pytest.raises(ValueError):require(q,(1,2))

def test_contract_10(q):
    with pytest.raises(ValueError):require(q,None)
