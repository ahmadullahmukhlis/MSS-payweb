import pytest
from pyweb import broadcast_bounded_channel_retention as m
from types import SimpleNamespace
from contextlib import nullcontext
def bus(ids):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:iter(ids),execute=lambda q:SimpleNamespace(rowcount=len(ids))))))
def allow(*args):return True

def test_validate_retention():
    with pytest.raises(ValueError):m.validate_retention("a",1,True)

def test_retention_cutoff():
    assert m.retention_cutoff(10,clock=lambda:100)==90

def test_validate_selection():
    with pytest.raises(ValueError):m.validate_selection([1,1])

def test_retention_preview():
    assert m.retention_preview(bus([1]),"a",before=10,actor=1,authorize=allow)["ids"]==(1,)

def test_validate_preview():
    assert m.validate_preview({"channel":"a","before":1,"ids":[1]})["ids"]==(1,)

def test_preview_report():
    assert m.preview_report({"channel":"a","before":1,"ids":[]})["selected"]==0

def test_execute_retention():
    assert m.execute_retention(bus([1]),{"channel":"a","before":1,"ids":[1]},actor=1,authorize=allow,confirmed=True)["deleted"]==1

def test_retention_result():
    assert m.retention_result({"selected":2,"deleted":1})["skipped"]==1

def test_require_complete():
    with pytest.raises(RuntimeError):m.require_complete({"selected":1,"deleted":0})

def test_execute_report():
    assert m.execute_report(None,{"channel":"a","before":1,"ids":[]},actor=1,authorize=allow,confirmed=True)["skipped"]==0
