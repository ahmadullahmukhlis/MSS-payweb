from pyweb.services import Cache

def test_remaining_ttl(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    cache=Cache()
    cache.put("key",None,ttl=5)
    clock[0]=102.5
    assert cache.ttl("key")==2.5
    assert cache.ttl("missing") is None
    clock[0]=105
    assert cache.ttl("key") is None
    assert not cache.has("key")
