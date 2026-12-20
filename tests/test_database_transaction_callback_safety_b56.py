import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_transaction_callback_safety import verify_rollback
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:c.execute(text('CREATE TABLE items (id INTEGER PRIMARY KEY)'))
    yield d;d.engine.dispose()
def count(d):
    with d.engine.connect() as c:return c.scalar(text('SELECT count(*) FROM items'))

def test_contract_1(db):
    assert verify_rollback(db)

def test_contract_2(db):
    assert verify_rollback(db,lambda c:c.execute(text('INSERT INTO items VALUES (1)'))) and count(db)==0

def test_contract_3(db):
    seen=[];verify_rollback(db,lambda c:seen.append(c.in_transaction()));assert seen==[True]

def test_contract_4(db):
    def fail(c):
        c.execute(text('INSERT INTO items VALUES (1)'));raise KeyError('probe')
    with pytest.raises(KeyError):verify_rollback(db,fail)
    assert count(db)==0

def test_contract_5(db):
    with pytest.raises(RuntimeError):verify_rollback(db,lambda c:c.rollback())

def test_contract_6(db):
    with pytest.raises(TypeError):verify_rollback(db,1)

def test_contract_7(db):
    verify_rollback(db,lambda c:c.execute(text('INSERT INTO items VALUES (1)')));assert verify_rollback(db,lambda c:c.execute(text('INSERT INTO items VALUES (1)')))

def test_contract_8(db):
    with db.engine.begin() as c:c.execute(text('INSERT INTO items VALUES (1)'))
    verify_rollback(db,lambda c:c.execute(text('DELETE FROM items')));assert count(db)==1

def test_contract_9(db):
    assert verify_rollback(db,lambda c:None)

def test_contract_10(db):
    verify_rollback(db)
    with db.engine.connect() as c:assert not c.in_transaction()
