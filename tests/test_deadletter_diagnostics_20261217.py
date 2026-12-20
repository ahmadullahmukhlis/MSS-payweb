import pytest
from pyweb import queue_deadletter_inspection as m
from unittest.mock import patch
def dead():return m.DeadLetters(None)
def rows():return [{"id":1,"name":"mail","attempts":3,"error":"hidden"},{"id":2,"name":"sync","attempts":1,"error":None}]

def test_metadata_page():
    d=dead()
    with patch.object(d,"list",return_value=rows()):assert "error" not in d.metadata_page()[0]

def test_page_report():
    d=dead()
    with patch.object(d,"list",return_value=rows()):assert d.page_report(limit=2)["next_cursor"]==2

def test_iter_metadata_pages():
    d=dead()
    with patch.object(d,"list",side_effect=[rows(),[]]):assert len(list(d.iter_metadata_pages(limit=2)))==2

def test_handler_counts():
    assert dead().handler_counts(rows())=={"mail":1,"sync":1}

def test_attempt_counts():
    assert dead().attempt_counts(rows())=={3:1,1:1}

def test_high_attempt_ids():
    assert dead().high_attempt_ids(rows(),2)==(1,)

def test_inspect_report():
    d=dead()
    with patch.object(d,"list",return_value=rows()):assert d.inspect_report()["handlers"]["mail"]==1

def test_validate_replay_ids():
    with pytest.raises(ValueError):
        dead().validate_replay_ids([1,1])

def test_replay_confirmed():
    with pytest.raises(PermissionError):
        dead().replay_confirmed([1])

def test_replay_report():
    d=dead()
    with patch.object(d,"replay_confirmed",return_value={1:True,2:False}):assert d.replay_report([1,2],confirmed=True)["unrecovered"]==(2,)
