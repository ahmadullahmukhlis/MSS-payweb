import pytest
from pyweb import queue_job_state_counts_by_handler as m
from unittest.mock import patch
def counts():return {"mail":{"pending":3,"running":1},"sync":{"failed":2}}

def test_validate_counts():
    with pytest.raises(ValueError):
        m.validate_counts({"a":{"pending":True}})

def test_handler_totals():
    assert m.handler_totals(counts())=={"mail":4,"sync":2}

def test_state_totals():
    assert m.state_totals(counts())["pending"]==3

def test_state_by_handler():
    assert m.state_by_handler(counts(),"failed")=={"mail":0,"sync":2}

def test_idle_handlers():
    assert m.idle_handlers({"mail":{}})==("mail",)

def test_handlers_over_threshold():
    assert m.handlers_over_threshold(counts(),"pending",2)==("mail",)

def test_largest_backlogs():
    assert m.largest_backlogs(counts(),1)==(("mail",3),)

def test_count_changes():
    assert m.count_changes({"a":{"pending":2}},{"a":{"pending":1}})=={"a":{"pending":-1}}

def test_handler_state_report():
    with patch.object(m,"handler_counts",return_value=counts()):assert m.handler_state_report(None,names=["mail","sync"])["handler_totals"]["mail"]==4

def test_require_backlog_limit():
    with pytest.raises(RuntimeError):
        m.require_backlog_limit(counts(),2)
