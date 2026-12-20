import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_correlated_existence import exists_expression as exists
class Row(Model):
    __tablename__='b57_exists'
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        Row.create(s,id=1);yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return q.session.scalar(select(exists(q,**kw)))

def test_contract_1(q):
    assert run(q)

def test_contract_2(q):
    assert not run(q.where('id',2))

def test_contract_3(q):
    assert not run(q,negate=True)

def test_contract_4(q):
    assert run(q.where('id',2),negate=True)

def test_contract_5(q):
    assert run(q,correlate=[])

def test_contract_6(q):
    assert run(q,correlate=[Row])

def test_contract_7(q):
    assert run(q.order_by('id').limit(1))

def test_contract_8(q):
    with pytest.raises(ValueError):run(q,negate=1)

def test_contract_9(q):
    with pytest.raises(ValueError):run(q,correlate='row')

def test_contract_10(q):
    with pytest.raises(ValueError):run(q,correlate=[Row]*33)
