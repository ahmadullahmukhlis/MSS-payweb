import pytest
from pyweb.testing_storage_scripted_failures import ScriptedStorage
class Storage:
    def get(self,k): return k
    def put(self,k,v): return v
    def exists(self,k): return True

def test_first_failure():
    s=ScriptedStorage(Storage(),{'get':[1]})
    with pytest.raises(OSError): s.get('a')

def test_retry_success():
    s=ScriptedStorage(Storage(),{'get':[1]})
    with pytest.raises(OSError): s.get('a')
    assert s.get('a')=='a'

def test_later_failure():
    s=ScriptedStorage(Storage(),{'get':[2]});assert s.get('a')=='a'
    with pytest.raises(OSError): s.get('a')

def test_independent_counters():
    s=ScriptedStorage(Storage(),{'get':[1]});assert s.put('a',2)==2
    assert s.snapshot()['get']==0

def test_passthrough():
    assert ScriptedStorage(Storage(),{}).exists('a')

def test_snapshot():
    s=ScriptedStorage(Storage(),{});s.get('a');assert s.snapshot()['get']==1

def test_snapshot_copy():
    s=ScriptedStorage(Storage(),{});s.snapshot()['get']=99
    assert s.snapshot()['get']==0

def test_unknown_operation():
    with pytest.raises(ValueError): ScriptedStorage(Storage(),{'exists':[1]})

def test_zero_index():
    with pytest.raises(ValueError): ScriptedStorage(Storage(),{'get':[0]})

def test_duplicate_index():
    with pytest.raises(ValueError): ScriptedStorage(Storage(),{'get':[1,1]})
