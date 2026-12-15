from pyweb.services import Cache

def test_cache_presence_with_null_and_expiry(monkeypatch):
    clock=[10]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    cache=Cache()
    cache.put("null",None,ttl=2)
    assert cache.has("null")
    assert not cache.has("missing")
    clock[0]=12
    assert not cache.has("null")
