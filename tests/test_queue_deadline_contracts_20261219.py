import pytest
from pyweb import queue_deadline_handlers as m
def handler(data):return data

def test_validate_timestamp():
    with pytest.raises(ValueError):m.validate_timestamp(float("nan"))

def test_deadline_after():
    assert m.deadline_after(10,clock=lambda:100).expires_at==110

def test_remaining_seconds():
    assert m.remaining_seconds(m.Deadline(10),clock=lambda:11)==0

def test_deadline_payload():
    assert m.deadline_payload({"x":1},m.Deadline(10))["data"]=={"x":1}

def test_parse_payload():
    with pytest.raises(ValueError):m.parse_payload({"data":1})

def test_require_live():
    with pytest.raises(TimeoutError):m.require_live(m.Deadline(10),clock=lambda:10)

def test_deadline_report():
    assert m.deadline_report(m.deadline_payload(1,m.Deadline(10)),clock=lambda:9)["remaining"]==1

def test_strict_deadline_handler():
    assert m.strict_deadline_handler(handler,clock=lambda:1)({"data":2,"expires_at":3})==2

def test_dispatch_deadline():
    from types import SimpleNamespace
    q=SimpleNamespace(dispatch=lambda n,p,**kw:p)
    assert m.dispatch_deadline(q,"a",1,m.Deadline(10),clock=lambda:1)["data"]==1

def test_deadline_batch_report():
    assert m.deadline_batch_report([{"data":1,"expires_at":2}],clock=lambda:2)["expired"]==1
