from pyweb import cache_ttl_jitter_policy as m
import pytest

def test_jitter_bounds():
    assert m.jitter_bounds(60,10)==(50,70)

def test_jitter_offset():
    assert -10<=m.jitter_offset('a',60,10)<=10

def test_jitter_inventory():
    assert m.jitter_inventory(['a','b'],60,0)=={'a':60,'b':60}

def test_jitter_groups():
    assert m.jitter_groups(['a','b'],60,0)=={60:('a','b')}

def test_jitter_report():
    assert m.jitter_report(['a'],60,0)=={'count':1,'minimum':60,'maximum':60,'ttls':{'a':60}}

def test_jitter_expirations():
    assert _expiry()==60

def test_jitter_percentage():
    assert m.jitter_percentage('a',60,0)==60

def test_jitter_clamped():
    assert m.jitter_clamped('a',60,0,minimum=10,maximum=50)==50

def test_jitter_factory():
    assert m.jitter_factory(60,0)('a')==60

def test_jitter_due_keys():
    assert _due()==('a',)

from datetime import datetime,timedelta,timezone
t=datetime(2026,1,1,tzinfo=timezone.utc)
def _expiry(): return (m.jitter_expirations(['a'],60,0,now=t)['a']-t).total_seconds()
def _due(): return m.jitter_due_keys(['a'],60,0,started=t,now=t+timedelta(seconds=60))
def test_reject_duplicate():
    with pytest.raises(ValueError): m.jitter_inventory(['a','a'],60,0)
