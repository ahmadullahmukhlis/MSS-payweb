import pytest
from pyweb.database import Database
from pyweb.queue_history import QueueAttempt,prune_batch
A='a'*32
B='b'*32
@pytest.fixture
def db(monkeypatch):
    monkeypatch.setattr('pyweb.queue_history.time.time',lambda:6000000)
    d=Database('sqlite://');QueueAttempt.__table__.create(d.engine)
    with d.transaction() as s:
        for worker,minute in [(A,1),(A,2),(B,3),(A,99999)]:
            s.add(QueueAttempt(worker=worker,outcome='done',minute=minute,runtime_ms=1))
    yield d;d.engine.dispose()
def count(db):
    with db.transaction() as s:return QueueAttempt.query(s).count()

def test_contract_1(db):
    assert prune_batch(db,days=1,worker=A,dry_run=True)=={'removed':0,'eligible':2,'more':False} and count(db)==4

def test_contract_2(db):
    assert prune_batch(db,days=1,worker=A,dry_run=True,limit=1)=={'removed':0,'eligible':1,'more':True}

def test_contract_3(db):
    assert prune_batch(db,days=1,worker=A)=={'removed':2,'more':False} and count(db)==2

def test_contract_4(db):
    assert prune_batch(db,days=1,worker=B)=={'removed':1,'more':False}

def test_contract_5(db):
    assert prune_batch(db,days=1,worker='c'*32,dry_run=True)=={'removed':0,'eligible':0,'more':False}

def test_contract_6(db):
    assert prune_batch(db,days=1,worker=A,limit=1)=={'removed':1,'more':True}

def test_contract_7(db):
    assert prune_batch(db,days=1,dry_run=True)['eligible']==3

def test_contract_8(db):
    with pytest.raises(ValueError):prune_batch(db,worker='bad')

def test_contract_9(db):
    with pytest.raises(ValueError):prune_batch(db,dry_run=1)

def test_contract_10(db):
    assert prune_batch(db,days=1)=={'removed':3,'more':False} and count(db)==1
