from pyweb.services import Cache
import pytest

def test_prune_expired_entries(monkeypatch):
    clock=[10]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    cache=Cache()
    cache.put_many({"a":1,"b":2},ttl=1)
    cache.put("live",3,ttl=20)
    clock[0]=12
    assert cache.prune(limit=1)==1
    assert cache.prune()==1
    assert cache.prune()==0
    assert cache.get("live")==3
    with pytest.raises(ValueError):cache.prune(limit=0)
