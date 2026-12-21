import pytest
from pyweb.database import Database
from pyweb.event_idempotency_store import *
@pytest.fixture
def store():
    db=Database("sqlite://");EventReceipt.__table__.create(db.engine)
    try:yield SQLEventReceipts(db)
    finally:db.engine.dispose()
def test_contains(store):assert not store.contains("c","e")
def test_claim(store):
    with store.db.transaction() as s:assert store.claim(s,"c","e",1) and not store.claim(s,"c","e",1)
def test_process(store):
    assert store.process("c","e",lambda s:1,created=1)["result"]==1
    assert not store.process("c","e",lambda s:2,created=1)["processed"]
def test_record(store):assert store.record("c","e",created=1)
def test_lookup(store):store.record("c","e",created=1);assert store.lookup("c","e")["created"]==1
def test_inventory(store):store.record("c","e",created=1);assert store.inventory("c")["items"][0]["event_id"]=="e"
def test_forget(store):store.record("c","e",created=1);assert not store.forget("c","e",expected_created=2)
def test_prune(store):store.record("c","e",created=1);assert store.prune("c",before=2)==1
def test_authorized(store):
    with pytest.raises(PermissionError):store.authorized_inventory("c",actor=None,authorize=lambda *_:True)
def test_batch(store):
    assert store.process_batch("c",[("a",1),("b",2)],lambda s,p:p,created=1)==("a","b")
