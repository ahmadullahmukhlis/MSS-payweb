import pytest
from pyweb import scheduler_deterministic_jitter as m

def test_jitter_offset():
    assert 0<=m.jitter_offset("a",100,10)<10

def test_slot_bounds():
    assert m.slot_bounds(100,10)==(100,109)

def test_slot_plan():
    assert m.slot_plan(["a"],10,1)=={"a":10}

def test_ordered_slots():
    assert m.ordered_slots(["b","a"],10,1)==(("a",10),("b",10))

def test_collision_groups():
    assert m.collision_groups(["a","b"],10,1)=={10:("a","b")}

def test_slot_histogram():
    assert m.slot_histogram(["a","b"],10,1)=={10:2}

def test_due_tasks():
    assert m.due_tasks(["a"],10,1,10)==("a",)

def test_next_due():
    assert m.next_due(["a"],10,1,9)==10

def test_recurring_slots():
    assert m.recurring_slots("a",10,5,1,3)==(10,15,20)

def test_jitter_report():
    assert m.jitter_report(["a","b"],10,1)["peak_tasks"]==2
