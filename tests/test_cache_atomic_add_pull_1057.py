import pytest
from pyweb.services import Cache

def test_add_and_pull_are_expiry_aware(monkeypatch):
    now=[100]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:now[0])
    c=Cache()
    assert c.add("x",None,ttl=5)
    assert not c.add("x",1)
    now[0]=105
    assert c.add("x",2)
    assert c.pull("x")==2
    assert c.pull("x","missing")=="missing"
    with pytest.raises(ValueError):c.add("x",1,ttl=True)
