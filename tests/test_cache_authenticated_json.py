import pytest
from pyweb.cache_authenticated_json import EncryptedJsonCache


class Cache:
    def __init__(self):
        self.data={}
    def put(self,key,value,ttl):
        self.data[key]=value
        self.ttl=ttl
    def get(self,key):
        return self.data.get(key)
    def forget(self,key):
        return self.data.pop(key,None) is not None


def make(backend,keys=None,active="old",namespace="app",**options):
    return EncryptedJsonCache(backend,keys or {"old":b"a"*32},
                              active=active,namespace=namespace,**options)


def test_encrypt_and_nonce():
    backend=Cache()
    cache=make(backend)
    cache.put("a",{"value":"private"},ttl=45)
    first=backend.data["a"]
    assert "private" not in first
    cache.put("a",{"value":"private"})
    assert first!=backend.data["a"]
    assert cache.get("a")=={"value":"private"}
    assert cache.get("absent",123)==123
    cache.put("null",None)
    assert cache.get("null",123) is None
    assert cache.forget("a")


def test_key_binding_and_tamper():
    backend=Cache()
    cache=make(backend)
    cache.put("a",1)
    backend.data["b"]=backend.data["a"]
    with pytest.raises(ValueError):
        cache.get("b")
    with pytest.raises(ValueError):
        make(backend,namespace="other").get("a")
    raw=backend.data["a"]
    prefix,identity,data=raw.split(":")
    import base64
    content=bytearray(base64.b64decode(data))
    content[-1]^=1
    backend.data["a"]=":".join((prefix,identity,base64.b64encode(content).decode()))
    with pytest.raises(ValueError):
        cache.get("a")


def test_rotation_and_retirement():
    backend=Cache()
    make(backend).put("a",1)
    rotated=make(backend,{"old":b"a"*32,"new":b"b"*32},active="new")
    assert rotated.get("a")==1
    rotated.put("b",2)
    assert rotated.key_status()["active"]=="new"
    retired=make(backend,{"new":b"b"*32},active="new")
    assert retired.get("b")==2
    with pytest.raises(ValueError):
        retired.get("a")


def test_budget():
    cache=make(Cache(),max_bytes=16)
    with pytest.raises(ValueError):
        cache.put("a","x"*20)
    with pytest.raises(ValueError):
        cache.put("a",1,ttl=False)
