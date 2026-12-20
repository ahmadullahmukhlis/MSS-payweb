import pytest
from pyweb.event_listener_priorities import PriorityEvents
from pyweb.event_scoped_subscription import Subscription, scoped_subscriptions

def test_scope_delivery():
    b=PriorityEvents()
    with scoped_subscriptions(b,[Subscription('x',lambda v:v)]):
        assert b.dispatch('x',1)==[1]

def test_scope_cleanup():
    b=PriorityEvents()
    with scoped_subscriptions(b,[Subscription('x',str)]): pass
    assert b.dispatch('x',1)==[]

def test_exception_cleanup():
    b=PriorityEvents()
    with pytest.raises(RuntimeError):
        with scoped_subscriptions(b,[Subscription('x',str)]): raise RuntimeError()
    assert b.dispatch('x',1)==[]

def test_permanent_preserved():
    b=PriorityEvents()
    b.listen('x',str)
    with scoped_subscriptions(b,[Subscription('x',int)]): pass
    assert b.dispatch('x',1)==['1']

def test_priority_order():
    b=PriorityEvents()
    with scoped_subscriptions(b,[Subscription('x',lambda v:1),Subscription('x',lambda v:2,priority=5)]):
        assert b.dispatch('x')==[2,1]

def test_once():
    b=PriorityEvents()
    with scoped_subscriptions(b,[Subscription('x',str,once=True)]):
        assert b.dispatch('x',1)==['1'] and b.dispatch('x',1)==[]

def test_invalid_atomic():
    b=PriorityEvents()
    with pytest.raises(ValueError):
        with scoped_subscriptions(b,[Subscription('x',str),Subscription('',str)]): pass
    assert b.dispatch('x',1)==[]

def test_bounded():
    with pytest.raises(ValueError):
        with scoped_subscriptions(PriorityEvents(),[Subscription('x',str)]*2,maximum=1): pass

def test_tokens():
    with scoped_subscriptions(PriorityEvents(),[Subscription('x',str)]) as tokens:
        assert len(tokens)==1

def test_nested():
    b=PriorityEvents()
    with scoped_subscriptions(b,[Subscription('x',str)]):
        with scoped_subscriptions(b,[Subscription('x',int)]): assert b.dispatch('x',1)==['1',1]
        assert b.dispatch('x',1)==['1']
