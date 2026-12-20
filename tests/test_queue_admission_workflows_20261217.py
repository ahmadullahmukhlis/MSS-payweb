import pytest
from pyweb import queue_dispatch_admission as m
class Queue:
    def __init__(self):self.records=[]
    def dispatch(self,name,payload,*,delay,session):self.records.append((name,payload,delay));return len(self.records)
def adapter(**kw):return m.AdmissionQueue(Queue(),lambda actor,name,payload:actor=="operator",**kw)

def test_validate_request():
    with pytest.raises(ValueError):
        adapter().validate_request("x",True)

def test_encode_payload():
    assert adapter().encode_payload({"x":1})=='{"x":1}'

def test_payload_size():
    assert adapter().payload_size({"x":1})==7

def test_remaining_payload_bytes():
    assert adapter(max_payload_bytes=10).remaining_payload_bytes(None)==6

def test_prepare_dispatch():
    with pytest.raises(PermissionError):
        adapter().prepare_dispatch("guest","mail")

def test_dispatch_checked():
    assert adapter().dispatch_checked("operator","mail",{"x":1})==1

def test_prepare_batch():
    assert adapter().prepare_batch("operator",[{"name":"mail"}])[0]["delay"]==0

def test_dispatch_batch():
    a=adapter();assert a.dispatch_batch("operator",[{"name":"a"},{"name":"b"}])==(1,2)

def test_batch_report():
    assert adapter().batch_report("operator",[{"name":"x"}])=={"count":1,"payload_bytes":4}

def test_with_payload_budget():
    with pytest.raises(ValueError):
        adapter().with_payload_budget(1).dispatch_checked("operator","mail")
