import pytest
from sqlalchemy import select
from pyweb.database import Database
from pyweb.event_outbox_dispatch import *
@pytest.fixture
def db():
    d=Database("sqlite://");OutboxEvent.__table__.create(d.engine)
    with d.transaction() as s:s.add(OutboxEvent(name="a",payload='{"x":1}',delivered=0))
    try:yield d
    finally:d.engine.dispose()
H={"a":lambda *a:None}
def test_registry():
    with pytest.raises(ValueError):outbox_consumer_registry({"a":1})
def test_select(db):
    with db.transaction() as s:assert outbox_consumer_select(s,H)[0]["name"]=="a"
def test_claim(db):
    with db.transaction() as s:assert outbox_consumer_claim(s,1,"a")=='{"x":1}'
def test_process(db):
    def fail(*a):raise ValueError()
    with db.transaction() as s:
        with pytest.raises(ValueError):outbox_consumer_process(s,1,"a",fail)
        assert s.scalar(select(OutboxEvent.delivered))==0
def test_batch(db):
    with db.transaction() as s:assert outbox_consumer_batch(s,H)==(1,)
def test_transaction(db):assert outbox_consumer_transaction(db,H)==(1,)
def test_auth(db):
    with pytest.raises(PermissionError):outbox_consumer_authorized(db,H,actor=None,authorize=lambda *_:True)
def test_backlog(db):assert outbox_consumer_backlog(db,H)=={"a":1}
def test_empty(db):
    with pytest.raises(RuntimeError):outbox_consumer_require_empty(db,H)
def test_service(db):assert outbox_consumer_service(db,H)()==(1,)
