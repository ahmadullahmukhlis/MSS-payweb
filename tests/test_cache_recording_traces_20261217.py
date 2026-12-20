import pytest
from pyweb import testing_cache_recording_adapter as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k,d=None):return self.data.get(k,d)
    def put(self,k,v,ttl):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)
def recorder():
    c=m.RecordingCache(Cache());c.put("a",1);c.get("a");return c

def test_trace():
    assert recorder().trace()==(("put","a"),("get","a"))

def test_matching():
    assert recorder().matching("get")==(("get","a"),)

def test_counts():
    assert recorder().counts()=={"put":1,"get":1}

def test_keys():
    assert recorder().keys()==("a",)

def test_assert_sequence():
    recorder().assert_trace_sequence(("put","a"),("get","a"))

def test_assert_no_operation():
    recorder().assert_no_operation("forget","a")

def test_assert_only():
    with pytest.raises(AssertionError):
        recorder().assert_only("get")

def test_checkpoint():
    assert recorder().checkpoint()==2

def test_since():
    assert recorder().since(1)==(("get","a"),)

def test_drain():
    c=recorder();assert len(c.drain())==2 and c.trace()==()
