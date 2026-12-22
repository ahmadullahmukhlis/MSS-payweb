from datetime import datetime,timedelta,timezone
from pyweb import scheduler_interval_alignment as m
import pytest
a=datetime(2026,12,21,tzinfo=timezone.utc)
step=timedelta(minutes=5)
def t(n): return a+timedelta(minutes=n)

def test_aligned_slot_bounds():
    assert m.aligned_slot_bounds(a,t(1),t(11),step)==(1,2)

def test_aligned_slot_pages():
    assert m.aligned_slot_pages(a,t(0),t(10),step,page_size=2)==((t(0),t(5)),(t(10),))

def test_aligned_slot_select():
    assert m.aligned_slot_select(a,[0,2],step)==(t(0),t(10))

def test_aligned_slot_require():
    assert m.aligned_slot_require(a,[t(0),t(10)],step)==(0,2)

def test_aligned_slot_missing():
    assert m.aligned_slot_missing(a,t(0),t(10),step,[t(0),t(10)])==(t(5),)

def test_aligned_slot_drift():
    assert m.aligned_slot_drift(a,t(6),step)==60

def test_aligned_slot_within_tolerance():
    assert m.aligned_slot_within_tolerance(a,t(6),step,seconds=60)

def test_aligned_slot_deadline():
    assert m.aligned_slot_deadline(a,t(1),step,t(4)) is None

def test_aligned_slot_budget_report():
    assert m.aligned_slot_budget_report(a,t(0),t(10),step,maximum=2)['within_budget'] is False

def test_aligned_slot_observation_report():
    assert m.aligned_slot_observation_report(a,t(0),t(10),step,[t(0),t(15)])=={'expected':3,'observed':1,'missing':(1,2),'outside':(3,)}

def test_non_aligned_observation():
    with pytest.raises(ValueError): m.aligned_slot_require(a,[t(1)],step)
