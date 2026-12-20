import pytest
from pyweb import queue_job_group_operator_summary as m
from unittest.mock import patch
def row():return {"id":"a"*32,"total":4,"counts":{"completed":2,"failed":1,"pending":1},"complete":False,"has_failures":True,"cancelled":False,"finished":None}
def auth():return {"actor":"operator","authorize":lambda a,g:True}

def test_validate_group_counts():
    assert m.validate_group_counts(row())["failed"]==1

def test_count_state():
    assert m.count_state(row(),"running")==0

def test_failed_groups():
    assert m.failed_groups([row()])==("a"*32,)

def test_incomplete_groups():
    assert m.incomplete_groups([row()])==("a"*32,)

def test_completed_fraction():
    assert m.completed_fraction(row())==.5

def test_require_visible_group():
    with patch.object(m,"group_summary",return_value=None),pytest.raises(LookupError):m.require_visible_group(None,"a"*32,**auth())

def test_inspect_groups():
    with patch.object(m,"group_summary",side_effect=[row(),None]):assert len(m.inspect_groups(None,["a"*32,"b"*32],**auth()))==1

def test_aggregate_states():
    assert m.aggregate_states([row(),row()])["failed"]==2

def test_groups_report():
    with patch.object(m,"inspect_groups",return_value=(row(),)):assert m.groups_report(None,["a"*32],**auth())["states"]["pending"]==1

def test_require_complete_group():
    with patch.object(m,"require_visible_group",return_value=row()),pytest.raises(RuntimeError):m.require_complete_group(None,"a"*32,**auth())
