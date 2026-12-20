import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast,BroadcastBus
from pyweb.broadcast_transaction_publish import publish_in_transaction as publish
@pytest.fixture
def db():
    d=Database('sqlite://');Broadcast.__table__.create(d.engine);yield d;d.engine.dispose()

def test_committed(db):
    with db.transaction() as s:i=publish(s,'a',{'x':1})
    assert BroadcastBus(db).poll('a')==[{'id':i,'payload':{'x':1}}]

def test_rollback(db):
    with pytest.raises(RuntimeError):
        with db.transaction() as s:
            publish(s,'a',1);raise RuntimeError('rollback')
    assert BroadcastBus(db).poll('a')==[]

def test_timestamp(db):
    with db.transaction() as s:i=publish(s,'a',1,clock=lambda:12.5);assert s.get(Broadcast,i).created==12

def test_exact_budget(db):
    with db.transaction() as s:assert publish(s,'a',1,max_bytes=1)>0

def test_oversize(db):
    with db.transaction() as s:
        with pytest.raises(ValueError):publish(s,'a','long',max_bytes=1)

def test_bad_channel(db):
    with db.transaction() as s:
        with pytest.raises(ValueError):publish(s,'a'+chr(10),1)

def test_nan_payload(db):
    with db.transaction() as s:
        with pytest.raises(ValueError):publish(s,'a',float('nan'))

def test_invalid_clock(db):
    with db.transaction() as s:
        with pytest.raises(ValueError):publish(s,'a',1,clock=lambda:float('nan'))

def test_invalid_limit(db):
    with db.transaction() as s:
        with pytest.raises(ValueError):publish(s,'a',1,max_bytes=True)

def test_no_transaction(db):
    class S:
        def in_transaction(self):return False
    with pytest.raises(RuntimeError):publish(S(),'a',1)
