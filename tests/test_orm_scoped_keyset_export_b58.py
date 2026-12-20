import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_keyset_export import export_pages
class Row(Model):
    __tablename__='b58_export'
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i in range(1,6):Row.create(s,id=i,owner=i%2)
        yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return [[r.id for r in p] for p in export_pages(q,**kw)]

def test_contract_1(q):
    assert run(q,size=2)==[[1,2],[3,4],[5]]

def test_contract_2(q):
    assert run(q.where('owner',1),size=2)==[[1,3],[5]]

def test_contract_3(q):
    assert run(q,size=2,after=2)==[[3,4],[5]]

def test_contract_4(q):
    assert run(q,size=2,descending=True)==[[5,4],[3,2],[1]]

def test_contract_5(q):
    assert run(q,size=2,descending=True,after=4)==[[3,2],[1]]

def test_contract_6(q):
    assert run(q,after=5)==[]

def test_contract_7(q):
    with pytest.raises(ValueError):run(q.limit(1))

def test_contract_8(q):
    with pytest.raises(ValueError):run(q,size=2,max_pages=1)

def test_contract_9(q):
    assert run(q.where('owner',0),size=2,max_pages=1)==[[2,4]]

def test_contract_10(q):
    with pytest.raises(ValueError):run(q,descending=1)
