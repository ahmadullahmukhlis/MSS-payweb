import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_scalar_subquery import scalar_subquery as scalar
class Row(Model):
    __tablename__='b58_scalar'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        Row.create(s,id=1,name='a');Row.create(s,id=2,name='b')
        yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return q.session.scalar(select(scalar(q,'name',**kw)))

def test_contract_1(q):
    assert run(q.where('id',1))=='a'

def test_contract_2(q):
    assert run(q.where('id',3)) is None

def test_contract_3(q):
    assert run(q.order_by('id',descending=True),single_row=True)=='b'

def test_contract_4(q):
    assert run(q.limit(0),single_row=True) is None

def test_contract_5(q):
    assert run(q.where('id',1),correlate=[])=='a'

def test_contract_6(q):
    assert run(q.where('id',2),correlate=[Row])=='b'

def test_contract_7(q):
    with pytest.raises(ValueError):scalar(q,'missing')

def test_contract_8(q):
    with pytest.raises(ValueError):run(q,single_row=1)

def test_contract_9(q):
    with pytest.raises(ValueError):run(q,correlate='row')

def test_contract_10(q):
    with pytest.raises(ValueError):run(q,correlate=[Row]*33)
