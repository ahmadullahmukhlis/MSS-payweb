import pytest
from pyweb.services import Cache

def test_cache_touch_does_not_revive_expired_entries(monkeypatch):
    clock=[10]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    cache=Cache()
    cache.put("a",None,ttl=5)
    clock[0]=12
    assert cache.touch("a",ttl=10)
    clock[0]=16
    assert cache.get("a","missing") is None
    clock[0]=22
    assert not cache.touch("a",ttl=10)
    assert cache.get("a","missing")=="missing"
    with pytest.raises(ValueError):cache.touch("a",ttl=0)
