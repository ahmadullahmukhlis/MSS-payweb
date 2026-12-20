import pytest
from pyweb import queue_terminal_payload_retention as m
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
def allow(*a):return True
def queue(ids):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:iter(ids)))))

def test_validate_retention():
    with pytest.raises(ValueError):m.validate_retention(1,True)

def test_retention_cutoff():
    assert m.retention_cutoff(10,clock=lambda:100)==90

def test_validate_selection():
    with pytest.raises(ValueError):m.validate_selection([1,1])

def test_retention_preview():
    with patch.object(m,"redact",return_value={"selected":[1],"redacted":0}):assert m.retention_preview(None,before=10,actor=1,authorize=allow)["selected"]==(1,)

def test_retention_report():
    assert m.retention_report({"selected":[1],"before":10})["selected_count"]==1

def test_select_retention_ids():
    assert m.select_retention_ids(queue([1]),[1],before=10)==(1,)

def test_execute_retention():
    assert m.execute_retention(None,{"selected":[],"before":10},actor=1,authorize=allow,confirmed=True)["redacted"]==0

def test_retention_result():
    assert m.retention_result({"selected":[1,2],"redacted":1})["skipped"]==1

def test_require_complete_retention():
    with pytest.raises(RuntimeError):m.require_complete_retention({"selected":[1],"redacted":0})

def test_execute_retention_report():
    assert m.execute_retention_report(None,{"selected":[],"before":10},actor=1,authorize=allow,confirmed=True)["skipped"]==0
