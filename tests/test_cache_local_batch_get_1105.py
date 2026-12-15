from pyweb.services import Cache
import pytest

def test_batch_get_preserves_null_and_expiry(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    c=Cache()
    c.put("null",None);c.put("expired",1,ttl=1)
    clock[0]=101
    assert c.get_many(["null","expired","missing"],"fallback")=={"null":None,"expired":"fallback","missing":"fallback"}
    with pytest.raises(ValueError):c.get_many(["null","null"])
