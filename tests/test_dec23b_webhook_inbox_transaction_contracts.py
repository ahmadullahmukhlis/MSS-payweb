from pyweb.persistent_webhook_inbox import *
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
@pytest.fixture
def session():
    engine=create_engine("sqlite://");InboxEvent.__table__.create(engine)
    with Session(engine) as s,s.begin(): yield s
    engine.dispose()

def test_inbox_identity(session):
    assert len(inbox_identity("s","e"))==64

def test_inbox_payload_digest(session):
    assert inbox_payload_digest({"a":1,"b":2})==inbox_payload_digest({"b":2,"a":1})

def test_inbox_status(session):
    assert inbox_status(session,"s","e",1)=="new"

def test_inbox_require_consistent(session):
    assert inbox_require_consistent(session,"s","e",1)=="new"

def test_inbox_consume_atomic(session):
    assert inbox_consume_atomic(session,"s","e",1,lambda s,p:None) is True

def test_inbox_consume_batch(session):
    assert inbox_consume_batch(session,[("s","e",1),("s","e",1)],lambda s,p:None)==(True,False)

def test_inbox_consumed(session):
    assert not inbox_consumed(session,"s","e")

def test_inbox_receipt(session):
    assert inbox_receipt(session,"s","e") is None

def test_inbox_batch_report(session):
    assert inbox_batch_report(session,[("s","e",1)])=={"new":1}

def test_inbox_consume_authorized(session):
    assert inbox_consume_authorized(session,"s","e",1,lambda s,p:None,actor="u",authorize=lambda *a:True)
