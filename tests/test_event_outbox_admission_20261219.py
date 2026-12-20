import pytest
from pyweb import event_outbox_dispatch as m
from unittest.mock import Mock
from types import SimpleNamespace
def session():return SimpleNamespace(in_transaction=lambda:True)
def outbox():
    o=Mock();o.enqueue.return_value=1;return o

def test_prepare_event():
    assert m.prepare_event("a",{"x":1})["bytes"]==8

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_batch([("a",{})],max_total=1)

def test_require_transaction():
    with pytest.raises(RuntimeError):m.require_transaction(SimpleNamespace(in_transaction=lambda:False))

def test_enqueue_checked():
    assert m.enqueue_checked(outbox(),session(),"a",{})==1

def test_enqueue_batch():
    assert m.enqueue_batch(outbox(),session(),[("a",{})])==(1,)

def test_enqueue_authorized():
    with pytest.raises(PermissionError):m.enqueue_authorized(outbox(),session(),[("a",{})],actor=1,authorize=lambda *a:False)

def test_batch_report():
    assert m.batch_report([("a",{})])["events"]=={"a":1}

def test_pending_page():
    from contextlib import nullcontext
    o=SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(execute=lambda q:iter([(1,"a"),(2,"b")])))))
    assert m.pending_page(o,actor=1,authorize=lambda *a:True,limit=1)["next_cursor"]==1

def test_inventory_report():
    assert m.inventory_report({"items":[],"next_cursor":None})["complete"]

def test_drain_authorized():
    o=outbox();o.drain.return_value=1;assert m.drain_authorized(o,actor=1,authorize=lambda *a:True,confirmed=True)==1
