import pytest
from pyweb.database import Database
from pyweb.event_consumer_checkpoint import *
@pytest.fixture
def store():
    db=Database("sqlite://");ConsumerCheckpointRow.__table__.create(db.engine)
    try:yield PersistentCheckpoints(db)
    finally:db.engine.dispose()
def test_create(store):assert store.create("a")==ConsumerCheckpoint("a")
def test_load(store):assert store.load("missing") is None
def test_require(store):
    with pytest.raises(LookupError):store.require("a")
def test_cas(store):
    a=store.create("a");assert store.compare_and_set(a,a.advance(1));assert not store.compare_and_set(a,a.advance(2))
def test_ack(store):store.create("a");assert store.acknowledge("a",1).offset==1
def test_batch(store):store.create("a");assert store.acknowledge_batch("a",[1,2]).offset==2
def test_consume(store):
    store.create("a")
    def fail(*args):raise ValueError("failed")
    with pytest.raises(ValueError):store.consume_transaction("a",[(1,"x")],fail)
    assert store.require("a").offset==0
def test_lag(store):store.create("a");assert store.lag("a",5)==5
def test_remove(store):assert store.remove(store.create("a"))
def test_auth(store):
    with pytest.raises(PermissionError):store.authorized_load("a",actor=None,authorize=lambda *_:True)
