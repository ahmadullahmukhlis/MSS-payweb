import pytest
from pyweb import queue_transactional_dispatch_batch as m
from types import SimpleNamespace
def queue():
    return SimpleNamespace(handlers={"a":lambda p:p},dispatch=lambda n,p,**kw:(n,p,kw["delay"]))
def session():return SimpleNamespace(in_transaction=lambda:True)

def test_validate_limits():
    with pytest.raises(ValueError):m.validate_limits(0,1,1)

def test_encode_payload():
    with pytest.raises(ValueError):m.encode_payload(float("nan"))

def test_prepare_job():
    assert m.prepare_job(queue(),"a",{"x":1},0)["bytes"]==7

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_batch(queue(),[("a",{},0)],max_total_bytes=1)

def test_batch_summary():
    assert m.batch_summary(m.prepare_batch(queue(),[("a",{},0)]))["handlers"]=={"a":1}

def test_dispatch_checked():
    assert m.dispatch_checked(queue(),[("a",{},0)],session=session())==(("a",{},0),)

def test_dispatch_authorized():
    with pytest.raises(PermissionError):m.dispatch_authorized(queue(),[("a",{},0)],session=session(),actor=1,authorize=lambda *a:False)

def test_dispatch_report():
    assert m.dispatch_report(queue(),[("a",{},0)],session=session())["count"]==1

def test_delayed_jobs():
    assert len(m.delayed_jobs(m.prepare_batch(queue(),[("a",{},2)])))==1

def test_require_registered_handlers():
    with pytest.raises(ValueError):m.require_registered_handlers(queue(),["missing"])
