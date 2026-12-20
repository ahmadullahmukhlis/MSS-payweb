import pytest
from pyweb import cache_json_codec_adapter as m
class Cache:
    def __init__(self):self.data={}
    def get(self,key):return self.data.get(key)
    def put(self,key,value,ttl):self.data[key]=value
    def forget(self,key):self.data.pop(key,None)
def cache():
    return m.JsonCache(Cache(),max_bytes=64)

def test_encode():
    assert cache().encode({"a":1})=='{"a":1}'

def test_decode_strict():
    with pytest.raises(ValueError):
        cache().decode_strict('{"a":1,"a":2}')

def test_get_strict():
    c=cache();c.put("x",{"a":1});assert c.get_strict("x")=={"a":1}

def test_get_object():
    c=cache();c.put("x",[])
    with pytest.raises(ValueError):
        c.get_object("x")

def test_get_array():
    c=cache();c.put("x",[1]);assert c.get_array("x")==[1]

def test_contains():
    c=cache();c.put("x",None);assert c.contains("x")

def test_get_many():
    c=cache();c.put("x",1);assert c.get_many(["x","y"])=={"x":1,"y":None}

def test_put_many():
    c=cache();c.put_many({"a":1,"b":2});assert c.get_strict("b")==2

def test_encoded_size():
    c=cache();c.put("x",1);assert c.encoded_size("x")==1

def test_forget_many():
    c=cache();c.put("x",1);c.forget_many(["x"]);assert not c.contains("x")
