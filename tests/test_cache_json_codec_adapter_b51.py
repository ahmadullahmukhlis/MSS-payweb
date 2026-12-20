import pytest
from pyweb.cache_json_codec_adapter import JsonCache
class Cache:
    def __init__(self):self.data={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,t):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)
def setup(**kw):return JsonCache(Cache(),**kw)

def test_roundtrip():
    c=setup();c.put('a',{'x':[1,True,None]});assert c.get('a')=={'x':[1,True,None]}

def test_default():
    assert setup().get('a',7)==7

def test_null():
    c=setup();c.put('a',None);assert c.get('a',7) is None

def test_duplicate():
    c=setup();c.cache.data['a']='{"x":1,"x":2}'
    with pytest.raises(ValueError):c.get('a')

def test_nonfinite():
    c=setup();c.cache.data['a']='1e999'
    with pytest.raises(ValueError):c.get('a')

def test_nan():
    c=setup();c.cache.data['a']='NaN'
    with pytest.raises(ValueError):c.get('a')

def test_key_type():
    with pytest.raises(ValueError):setup().put('a',{1:2})

def test_budget():
    with pytest.raises(ValueError):setup(max_bytes=2).put('a','long')

def test_depth():
    v=[]
    for _ in range(66):v=[v]
    with pytest.raises(ValueError):setup().put('a',v)

def test_forget():
    c=setup();c.put('a',1);c.forget('a');assert c.get('a') is None
