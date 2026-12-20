import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from pyweb.database import Database
from pyweb.database_savepoint_constraint_recovery import attempt_insert as attempt
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:c.execute(text('CREATE TABLE items (id INTEGER PRIMARY KEY)'))
    yield d;d.engine.dispose()
def insert(s,i):return s.execute(text('INSERT INTO items VALUES (:id)'),{'id':i})
def count(d):
    with d.engine.connect() as c:return c.scalar(text('SELECT count(*) FROM items'))

def test_contract_1(db):
    with db.transaction() as s:assert attempt(s,lambda x:insert(x,1))[0]
    assert count(db)==1

def test_contract_2(db):
    with pytest.raises(RuntimeError):
        with db.transaction() as s:
            attempt(s,lambda x:insert(x,1));raise RuntimeError('rollback')
    assert count(db)==0

def test_contract_3(db):
    with db.transaction() as s:
        insert(s,1);assert attempt(s,lambda x:insert(x,1))==(False,None);assert attempt(s,lambda x:insert(x,2))[0]
    assert count(db)==2

def test_contract_4(db):
    with db.transaction() as s:
        insert(s,1);assert attempt(s,lambda x:insert(x,1),recover=lambda e:True)==(False,None)

def test_contract_5(db):
    with db.transaction() as s:
        insert(s,1)
        with pytest.raises(IntegrityError):attempt(s,lambda x:insert(x,1),recover=lambda e:False)
        assert attempt(s,lambda x:insert(x,2))[0]

def test_contract_6(db):
    with db.transaction() as s:
        insert(s,1)
        with pytest.raises(TypeError):attempt(s,lambda x:insert(x,1),recover=lambda e:1)

def test_contract_7(db):
    with Session(db.engine) as s:
        with pytest.raises(RuntimeError):attempt(s,lambda x:None)

def test_contract_8(db):
    with db.transaction() as s:
        with pytest.raises(TypeError):attempt(s,None)

def test_contract_9(db):
    with db.transaction() as s:
        with pytest.raises(TypeError):attempt(s,lambda x:None,recover=1)

def test_contract_10(db):
    with db.transaction() as s:assert attempt(s,lambda x:'result')==(True,'result')
