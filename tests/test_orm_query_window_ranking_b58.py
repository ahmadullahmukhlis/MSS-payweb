import pytest
from itertools import repeat
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_window_ranking import ranked_records
class Row(Model):
    __tablename__='b58_rank'
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[str]
    score:Mapped[int]
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i,(g,v) in enumerate([('a',10),('a',10),('a',20),('b',30)],1):Row.create(s,id=i,group=g,score=v)
        yield Row.query(s)
    d.engine.dispose()
def run(q,**kw):return ranked_records(q,fields=['score'],order_by='score',**kw)

def test_contract_1(q):
    assert [r['row_rank'] for r in run(q)]==[1,1,3,4]

def test_contract_2(q):
    assert [r['row_rank'] for r in run(q,dense=True)]==[1,1,2,3]

def test_contract_3(q):
    assert run(q,descending=True)[0]['score']==30

def test_contract_4(q):
    assert [r['row_rank'] for r in run(q,partition_by=['group'])]==[1,1,1,3]

def test_contract_5(q):
    assert run(q.where('id',99))==[]

def test_contract_6(q):
    with pytest.raises(ValueError):run(q,max_rows=3)

def test_contract_7(q):
    with pytest.raises(ValueError):run(q,dense=1)

def test_contract_8(q):
    with pytest.raises(ValueError):run(q,descending=1)

def test_contract_9(q):
    with pytest.raises(ValueError):run(q,partition_by=['group','group'])

def test_contract_10(q):
    with pytest.raises(ValueError):ranked_records(q,fields=repeat('score'),order_by='score')
