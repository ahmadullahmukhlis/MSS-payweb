from pyweb import cache_ttl_jitter_policy as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)

def test_jitter_validate_policy():
    assert m.jitter_validate_policy(10,2)['minimum']==8

def test_jitter_bounded_inventory():
    assert m.jitter_bounded_inventory(['a'],10,0)=={'a':10}

def test_jitter_capacity_report():
    assert m.jitter_capacity_report(['a','b'],10,0,capacity=1)['overloaded']==(10,)

def test_jitter_require_capacity():
    assert m.jitter_require_capacity(['a'],10,0,capacity=1)=={'a':10}

def test_jitter_remaining_inventory():
    assert m.jitter_remaining_inventory(['a'],10,0,started=now,now=now+timedelta(seconds=3))=={'a':7}

def test_jitter_expiring_between():
    assert m.jitter_expiring_between(['a'],10,0,started=now,lower=now,upper=now+timedelta(seconds=11))==('a',)

def test_jitter_policy_document():
    assert m.jitter_policy_document(10,2)['spread']==2

def test_jitter_from_document():
    assert m.jitter_from_document(m.jitter_policy_document(10,0))('a')==10

def test_jitter_policy_digest():
    assert len(m.jitter_policy_digest(m.jitter_policy_document(10,0)))==64

def test_jitter_policy_delta():
    assert m.jitter_policy_delta(['a'],m.jitter_policy_document(10,0),m.jitter_policy_document(20,0))=={'a':10}

def test_budget():
    with pytest.raises(ValueError): m.jitter_validate_policy(31536000,1)
