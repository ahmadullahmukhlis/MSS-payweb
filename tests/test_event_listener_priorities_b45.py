import pytest
from pyweb.event_listener_priorities import PriorityEvents

def test_order():
    e=PriorityEvents();e.listen('x',lambda p:1);e.listen('x',lambda p:2,priority=2)
    assert e.dispatch('x')==[2,1]

def test_inventory():
    e=PriorityEvents();t=e.listen('x',lambda p:None,priority=2,once=True)
    assert e.inventory('x')==[{'token':t,'priority':2,'once':True}]

def test_once_removed():
    e=PriorityEvents();e.listen('x',lambda p:1,once=True);e.dispatch('x')
    assert e.inventory('x')==[]

def test_event_isolation():
    e=PriorityEvents();e.listen('y',lambda p:1)
    assert e.inventory('x')==[]

def test_budget():
    e=PriorityEvents(maximum=1);e.listen('x',lambda p:1)
    with pytest.raises(ValueError):e.listen('y',lambda p:2)

def test_capacity_reused():
    e=PriorityEvents(maximum=1);t=e.listen('x',lambda p:1);e.remove(t);assert e.listen('x',lambda p:2)>t

def test_bool_token():
    e=PriorityEvents();e.listen('x',lambda p:1);assert not e.remove(True)

def test_priority_cap():
    with pytest.raises(ValueError):PriorityEvents().listen('x',lambda p:1,priority=2**31)

def test_name_cap():
    with pytest.raises(ValueError):PriorityEvents().listen('x'*201,lambda p:1)

def test_invalid_budget():
    with pytest.raises(ValueError):PriorityEvents(maximum=0)
