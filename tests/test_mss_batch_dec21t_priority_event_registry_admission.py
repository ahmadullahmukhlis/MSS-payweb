from pyweb import event_listener_priorities as m
import pytest
def fn(v): return v
def sample():
    bus=m.PriorityEvents(maximum=4);bus.listen('a',fn,priority=2);bus.listen('b',fn,once=True);return bus

def test_listener_token_inventory():
    assert m.listener_token_inventory(sample())==(1,2)

def test_listener_once_inventory():
    assert m.listener_once_inventory(sample())[0]['event']=='b'

def test_listener_event_exists():
    assert m.listener_event_exists(sample(),'a')

def test_listener_priority_range():
    assert m.listener_priority_range(sample(),'a')==(2,2)

def test_listener_capacity_report():
    assert m.listener_capacity_report(sample())=={'maximum':4,'used':2,'remaining':2}

def test_listener_require_events():
    assert m.listener_require_events(sample(),['a'])==('a',)

def test_listener_select_tokens():
    assert m.listener_select_tokens(sample(),[2])[0]['once']

def test_listener_require_capacity():
    assert m.listener_require_capacity(sample(),2)==2

def test_listener_remove_once():
    assert m.listener_remove_once(sample(),'b',confirmed=True)==(2,)

def test_listener_registry_contract():
    assert m.listener_registry_contract(sample(),{'a':2})=={'a':{'expected':2,'actual':1}}
