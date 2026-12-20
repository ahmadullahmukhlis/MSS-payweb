import pytest
from pyweb.services import Cache
from pyweb.testing_cache_recording_adapter import RecordingCache
def cache(**kw):return RecordingCache(Cache(),**kw)

def test_snapshot():
    c=cache();c.get('a');assert c.snapshot()==(('get','a'),)

def test_empty():
    assert cache().snapshot()==()

def test_sequence():
    c=cache();c.put('a',1);c.get('a');c.assert_sequence([('put','a'),('get','a')])

def test_wrong_order():
    c=cache();c.get('a');c.get('b')
    with pytest.raises(AssertionError):c.assert_sequence([('get','b'),('get','a')])

def test_reset():
    c=cache(limit=1);c.put('a',1);c.reset();assert c.get('a')==1 and c.snapshot()==(('get','a'),)

def test_limit():
    c=cache(limit=1);c.get('a')
    with pytest.raises(RuntimeError):c.put('b',1)
    assert c.cache.get('b') is None

def test_value_copy():
    c=cache();v={'a':1};c.put('x',v);v['a']=2;assert c.get('x')=={'a':1}

def test_zero_count():
    cache().assert_operation('get','a',count=0)

def test_invalid_count():
    with pytest.raises(ValueError):cache().assert_operation('get','a',count=True)

def test_invalid_sequence():
    with pytest.raises(ValueError):cache().assert_sequence([('delete','a')])
