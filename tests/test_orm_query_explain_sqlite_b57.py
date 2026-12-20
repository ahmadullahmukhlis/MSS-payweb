import pytest
from types import SimpleNamespace
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_explain_sqlite import explain
class Row(Model):
    __tablename__='b57_plan'
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:yield Row.query(s)
    d.engine.dispose()

def test_contract_1(q):
    assert explain(q)

def test_contract_2(q):
    assert all('detail' in row for row in explain(q))

def test_contract_3(q):
    assert explain(q,details_only=True)==[row['detail'] for row in explain(q)]

def test_contract_4(q):
    assert all(isinstance(v,str) for v in explain(q,details_only=True))

def test_contract_5(q):
    assert explain(q.where('id',1))

def test_contract_6(q):
    assert explain(q.filter(Row.id.in_([1,2,3])))

def test_contract_7(q):
    assert len(explain(q,max_rows=1))==1

def test_contract_8(q):
    with pytest.raises(ValueError):explain(q,max_rows=True)

def test_contract_9(q):
    with pytest.raises(ValueError):explain(q,details_only=1)

def test_contract_10(q):
    with pytest.raises(ValueError):explain(q,max_rows=10001)
