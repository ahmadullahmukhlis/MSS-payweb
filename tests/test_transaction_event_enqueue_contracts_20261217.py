import pytest
from pyweb import events_transaction_batch_dispatch as m
from types import SimpleNamespace
class Queue:
    handlers={"send":lambda p:None}
    def dispatch(self,n,p,**kw):return n,p
def session(active=True):return SimpleNamespace(in_transaction=lambda:active)

def test_validate_mapping():
    with pytest.raises(ValueError):m.validate_mapping(Queue(),{"a":"missing"})

def test_encode_event():
    with pytest.raises(ValueError):m.encode_event("a",float("nan"))

def test_prepare_event():
    assert m.prepare_event(Queue(),"a",1,{"a":"send"})==("send",{"event":"a","data":1})

def test_prepare_events():
    with pytest.raises(ValueError):m.prepare_events(Queue(),[("a",1),("a",2)],{"a":"send"},limit=1)

def test_prepared_summary():
    assert m.prepared_summary([("send",{"event":"a","data":1})])["events"]=={"a":1}

def test_enqueue_checked():
    with pytest.raises(RuntimeError):m.enqueue_checked(Queue(),[],{"a":"send"},session=session(False))

def test_enqueue_report():
    assert m.enqueue_report(Queue(),[("a",1)],{"a":"send"},session=session())["count"]==1

def test_unmapped_events():
    assert m.unmapped_events(["a","b","b"],{"a":"send"})==("b",)

def test_handler_events():
    assert m.handler_events(Queue(),{"a":"send","b":"send"})=={"send":("a","b")}

def test_require_mapping():
    with pytest.raises(ValueError):m.require_mapping(Queue(),{"a":"send"},["b"])
