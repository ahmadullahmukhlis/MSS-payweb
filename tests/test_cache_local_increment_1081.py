import pytest
from pyweb.services import Cache

def test_increment_preserves_expiration(monkeypatch):
    now=[100]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:now[0])
    c=Cache()
    assert c.increment("n",2,ttl=5)==2
    now[0]=104
    assert c.increment("n",-1)==1
    now[0]=105
    assert c.get("n") is None
    assert c.increment("n")==1
    c.put("bad",True)
    with pytest.raises(TypeError):c.increment("bad")
    assert c.get("bad") is True
