import pytest
from itertools import repeat
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_transactional_chunk_insert import insert_rows
class B56Item(Model):
    __tablename__='b56_insert_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
@pytest.fixture
def session():
    d=Database('sqlite://');B56Item.__table__.create(d.engine)
    with d.transaction() as s:yield s
    d.engine.dispose()
def put(s,rows,**kw):return insert_rows(s,B56Item,rows,allowed=['name'],**kw)

def test_contract_1(session):
    assert [r.name for r in put(session,[{'name':'a'},{'name':'b'}],required=['name'])]==['a','b']

def test_contract_2(session):
    assert put(session,[])==[]

def test_contract_3(session):
    assert put(session,[{'name':'a'}],max_rows=1)[0].id

def test_contract_4(session):
    with pytest.raises(ValueError):put(session,[{'name':'a'},{'name':'b'}],max_rows=1)
    assert B56Item.query(session).count()==0

def test_contract_5(session):
    with pytest.raises(ValueError):put(session,[{'name':'a'},{}],required=['name'])
    assert B56Item.query(session).count()==0

def test_contract_6(session):
    with pytest.raises(ValueError):put(session,[{'name':'a','id':1}])

def test_contract_7(session):
    with pytest.raises(ValueError):put(session,[],required=['id'])

def test_contract_8(session):
    with pytest.raises(ValueError):insert_rows(session,B56Item,[],allowed='name')

def test_contract_9(session):
    with pytest.raises(ValueError):insert_rows(session,B56Item,[],allowed=repeat('name'))

def test_contract_10(session):
    with pytest.raises(ValueError):put(session,[{'name':'a'},None])
    assert B56Item.query(session).count()==0
