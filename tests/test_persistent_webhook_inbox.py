import pytest
from pyweb.database import Database
from pyweb.persistent_webhook_inbox import InboxEvent,consume

def test_inbox():
    db=Database("sqlite://")
    InboxEvent.__table__.create(db.engine)
    with db.transaction() as s:assert consume(s,"provider","1",{"x":1},lambda s,p:None)
    with db.transaction() as s:assert not consume(s,"provider","1",{"x":1},lambda s,p:pytest.fail("duplicate"))
    with pytest.raises(ValueError):
        with db.transaction() as s:consume(s,"provider","1",{"x":2},lambda s,p:None)


def test_handler_failure_rolls_back_inbox_and_allows_retry():
    db=Database("sqlite://")
    InboxEvent.__table__.create(db.engine)
    def fail(s,p):raise RuntimeError("handler failed")
    try:
        with pytest.raises(RuntimeError):
            with db.transaction() as s:consume(s,"provider","retry",{"x":1},fail)
        with db.transaction() as s:
            assert consume(s,"provider","retry",{"x":1},lambda s,p:None)
    finally:db.engine.dispose()
