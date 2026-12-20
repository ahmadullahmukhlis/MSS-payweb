import pytest
from pyweb.testing_cache_recording_adapter import RecordingCache
from pyweb.testing_cache_operation_sequence import assert_cache_sequence
class Backend:
    def get(self,k,d=None): return d
    def put(self,k,v,ttl): pass
    def forget(self,k): pass
def cache():
    c=RecordingCache(Backend())
    c.get('a'); c.put('a',1); c.forget('b')
    return c

def test_exact_sequence():
    assert assert_cache_sequence(cache(),[('get','a'),('put','a'),('forget','b')])==3

def test_subsequence():
    assert assert_cache_sequence(cache(),[('get','a'),('forget','b')],exact=False)==2

def test_wrong_order():
    with pytest.raises(AssertionError): assert_cache_sequence(cache(),[('forget','b'),('get','a')],exact=False)

def test_exact_rejects_extra():
    with pytest.raises(AssertionError): assert_cache_sequence(cache(),[('get','a')])

def test_empty_exact():
    assert assert_cache_sequence(RecordingCache(Backend()),[])==0

def test_empty_subsequence():
    assert assert_cache_sequence(cache(),[],exact=False)==0

def test_unknown_operation():
    with pytest.raises(ValueError): assert_cache_sequence(cache(),[('delete','a')])

def test_sequence_budget():
    with pytest.raises(ValueError): assert_cache_sequence(cache(),[('get','a')]*2,maximum=1)

def test_repeat_count():
    with pytest.raises(AssertionError): assert_cache_sequence(cache(),[('get','a')]*2,exact=False)

def test_record_preserved():
    c=cache(); old=list(c.operations)
    assert_cache_sequence(c,[],exact=False)
    assert c.operations==old
