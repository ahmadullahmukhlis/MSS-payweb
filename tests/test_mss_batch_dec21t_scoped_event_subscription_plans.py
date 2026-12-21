from pyweb import event_scoped_subscription as m
import pytest
def fn(value): return value
def other(value): return value
rows=[m.Subscription('a',fn,2),m.Subscription('b',other,1,True)]

def test_subscription_plan():
    assert m.subscription_plan(rows)==tuple(rows)

def test_subscription_events():
    assert m.subscription_events(rows)==('a','b')

def test_subscription_counts():
    assert m.subscription_counts(rows)=={'a':1,'b':1}

def test_subscription_once():
    assert m.subscription_once(rows)==(rows[1],)

def test_subscription_for_event():
    assert m.subscription_for_event(rows,'a')==(rows[0],)

def test_subscription_ordered():
    assert m.subscription_ordered(rows[::-1])==tuple(rows)

def test_subscription_unique():
    assert m.subscription_unique(rows)==tuple(rows)

def test_subscription_require_events():
    assert m.subscription_require_events(rows,['a'])==tuple(rows)

def test_subscription_report():
    assert m.subscription_report(rows)=={'total':2,'events':{'a':1,'b':1},'once':1}

def test_scoped_unique_subscriptions():
    assert _scope()

def _scope():
    bus=m.PriorityEvents()
    with m.scoped_unique_subscriptions(bus,rows) as tokens:
        assert len(tokens)==2
    return True

def test_duplicate():
    with pytest.raises(ValueError): m.subscription_unique([rows[0],rows[0]])
