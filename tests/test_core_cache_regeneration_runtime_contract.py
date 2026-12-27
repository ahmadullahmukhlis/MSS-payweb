import pytest
from pyweb.cache_stampede_control import CachedLoader,load_authorized,warm_authorized,warm_report
class Cache:
    def __init__(self):self.rows={}
    def get(self,k,d):return self.rows.get(k,d)
    def put(self,k,v,ttl):self.rows[k]=v
class Leases:
    def __init__(self):self.released=[]
    def acquire(self,k,ttl):return "owner"
    def release(self,k,t):self.released.append(k)
def loader(**kw):return CachedLoader(Cache(),Leases(),**kw)
async def async_fn(*args):return True
def test_backend():
    with pytest.raises(TypeError):CachedLoader(None,None)
def test_namespace():
    with pytest.raises(ValueError):loader(namespace="bad\n")
def test_key():
    with pytest.raises(ValueError):loader().get("bad\n",lambda:1)
def test_lock_collision():
    assert loader(namespace="a:b").lock_key("c")!=loader(namespace="a").lock_key("b:c")
def test_lock_bound():assert len(loader().lock_key("x"*1024))<100
def test_async_load():
    l=loader()
    with pytest.raises(TypeError):l.get("x",async_fn)
    assert l.leases.released and not l.cache.rows
def test_async_clock():
    with pytest.raises(TypeError):loader(clock=async_fn).get("x",lambda:1)
def test_async_auth():
    with pytest.raises(TypeError):load_authorized(loader(),"x",lambda:1,actor=1,authorize=async_fn)
def test_async_batch_auth():
    with pytest.raises(TypeError):warm_authorized(loader(),[("x",lambda:1)],actor=1,authorize=async_fn)
def test_preflight():
    with pytest.raises(ValueError):warm_report(loader(),[("x",lambda:1)],ttl=0)
