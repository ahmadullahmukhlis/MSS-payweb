from pyweb.services import Cache
from unittest.mock import Mock

def test_replace():
    cache=Cache();cache.put("a",1)
    assert cache.replace("a",2)
    assert cache.get("a")==2
    assert not cache.replace("missing",3)

def test_remember():
    cache=Cache();loader=Mock(return_value=None)
    assert cache.remember("a",loader) is None
    assert cache.remember("a",loader) is None
    loader.assert_called_once_with()

def test_decrement():
    cache=Cache();cache.put("a",10)
    assert cache.decrement("a",3)==7

def test_has_many():
    cache=Cache();cache.put("a",None)
    assert cache.has_many(["a","b"])=={"a":True,"b":False}

def test_touch_many(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.services.time.monotonic",lambda:clock[0])
    cache=Cache();cache.put_many({"a":1,"b":2},ttl=10)
    clock[0]=105
    assert cache.touch_many(["a","c"],20)==1
    clock[0]=115
    assert cache.get("a")==1 and not cache.has("b")
