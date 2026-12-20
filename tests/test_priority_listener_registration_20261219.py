import pytest
from pyweb import event_listener_priorities as m
def listener(payload):return payload

def test_validate_registration():
    with pytest.raises(ValueError):m.validate_registration("a",listener,True,False)

def test_register_checked():
    e=m.PriorityEvents();assert m.register_checked(e,"a",listener)==1

def test_listener_inventory():
    e=m.PriorityEvents();m.register_checked(e,"a",listener,priority=2);assert m.listener_inventory(e)[0]["priority"]==2

def test_event_names():
    assert m.event_names(m.PriorityEvents())==()

def test_listener_counts():
    e=m.PriorityEvents();e.listen("a",listener);assert m.listener_counts(e)=={"a":1}

def test_register_batch():
    e=m.PriorityEvents();assert m.register_batch(e,[("a",listener,0,False)])==(1,)

def test_remove_batch():
    e=m.PriorityEvents();t=e.listen("a",listener);assert m.remove_batch(e,[t])==(t,)

def test_remove_event():
    e=m.PriorityEvents();e.listen("a",listener);assert m.remove_event(e,"a",confirmed=True)==1

def test_dispatch_checked():
    e=m.PriorityEvents();e.listen("a",listener);assert m.dispatch_checked(e,"a",2)==[2]

def test_registry_report():
    e=m.PriorityEvents();e.listen("a",listener,once=True);assert m.registry_report(e)["once"]==1
