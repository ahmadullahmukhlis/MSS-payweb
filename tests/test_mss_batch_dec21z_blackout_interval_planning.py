from datetime import datetime,timedelta,timezone
from pyweb import scheduler_blackout_policy as m
import pytest
a=datetime(2026,12,21,tzinfo=timezone.utc)
def t(n): return a+timedelta(hours=n)
rows=[(t(1),t(2)),(t(3),t(4))]

def test_blackout_union():
    assert m.blackout_union(rows,[(t(2),t(3))])==((t(1),t(4)),)

def test_blackout_intersection():
    assert m.blackout_intersection(rows,[(t(0),t(1.5))])==((t(1),t(1.5)),)

def test_blackout_difference():
    assert m.blackout_difference(rows,[(t(1),t(1.5))])[0]==(t(1.5),t(2))

def test_blackout_window_budget():
    assert m.blackout_window_budget(t(0),t(4),rows,maximum_fraction=.5)

def test_require_blackout_budget():
    assert m.require_blackout_budget(t(0),t(4),rows,maximum_fraction=.5)['blocked']==timedelta(hours=2)

def test_last_available_slot():
    assert m.last_available_slot(t(0),t(5),rows,duration=timedelta(hours=1))==(t(4),t(5))

def test_available_slot_count():
    assert m.available_slot_count(t(0),t(5),rows,duration=timedelta(hours=1))==3

def test_blackout_transition_plan():
    assert m.blackout_transition_plan(t(0),t(5),rows)[0]=={'instant':t(1),'blocked':True}

def test_blackout_require_clear():
    assert m.blackout_require_clear(t(4),t(5),rows)==(t(4),t(5))

def test_blackout_batch_report():
    assert len(m.blackout_batch_report([(t(0),t(5))],rows))==1

