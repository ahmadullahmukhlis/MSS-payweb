import pytest
from pyweb.services import Cache
def test_batch_write_expiry_and_preflight(monkeypatch):
    clock=[10]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    c=Cache()
    assert c.put_many({"a":None,"b":2},ttl=5)==2
    assert c.get_many(["a","b"])=={"a":None,"b":2}
    with pytest.raises(ValueError):c.put_many({"b":3,"":4})
    assert c.get("b")==2
    clock[0]=15
    assert c.get_many(["a","b"],"missing")=={"a":"missing","b":"missing"}
