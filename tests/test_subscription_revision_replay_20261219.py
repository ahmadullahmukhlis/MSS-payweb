import pytest
from pyweb import billing_subscription_event_policy as m
def event(rev,status="active",identity="sub_a"):return m.SubscriptionEvent(identity,rev,status)

def test_validate_event():
    with pytest.raises(ValueError):m.validate_event(event(1,identity="bad"))

def test_event_decision():
    assert m.event_decision(event(2),event(1))=="stale"

def test_decode_event():
    assert m.decode_event({"subscription":"sub_a","revision":1,"status":"active"})==event(1)

def test_encode_event():
    assert m.encode_event(event(1))["revision"]==1

def test_replay_events():
    assert m.replay_events([event(2),event(1),event(2)])["decisions"]==("created","stale","duplicate")

def test_replay_report():
    assert m.replay_report([event(1)])["counts"]=={"created":1}

def test_revision_gaps():
    assert m.revision_gaps([event(1),event(4)])==((2,3),)

def test_require_contiguous():
    with pytest.raises(ValueError):m.require_contiguous([event(1),event(3)])

def test_replay_subscriptions():
    assert len(m.replay_subscriptions([event(1),event(1,identity="sub_b")]))==2

def test_state_changes():
    assert m.state_changes({"sub_a":event(1)},{"sub_a":event(2)})["changed"]==("sub_a",)
