import pytest
from pyweb.services import Cache
from pyweb.testing_cache_recording_adapter import RecordingCache

def test_operations():
    cache=RecordingCache(Cache())
    value={"id":1}
    cache.put("record",value)
    value["id"]=2
    assert cache.get("record")=={"id":1}
    cache.forget("record")
    assert cache.get("record") is None
    cache.assert_operation("get","record",count=2)
    with pytest.raises(AssertionError):cache.assert_operation("put","missing")
