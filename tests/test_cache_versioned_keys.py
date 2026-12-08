from pyweb.services import Cache
from pyweb.cache_versioned_keys import VersionedCache

def test_isolation():
    cache=Cache()
    a=VersionedCache(cache,"users","1")
    b=VersionedCache(cache,"users","2")
    a.put("profile",None)
    assert a.get("profile","missing") is None
    assert b.get("profile","missing")=="missing"
    a.forget("profile")
    assert a.get("profile","missing")=="missing"
