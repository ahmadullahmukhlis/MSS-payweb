import pytest
from pyweb.cache_bulk_read_through import BulkCache
class Backend:
    def __init__(self):self.data={};self.writes=[]
    def get(self,k,d):return self.data.get(k,d)
    def put(self,k,v,ttl):self.writes.append(k);self.data[k]=v
def test_backend():
    with pytest.raises(TypeError):BulkCache(None)
def test_controls():
    with pytest.raises(ValueError):BulkCache(Backend()).get_many(["a\n"],lambda k:{})
def test_maximum():
    with pytest.raises(ValueError):BulkCache(Backend()).get_many(["a"]*501,lambda k:{})
@pytest.mark.parametrize("method",["get_many","refresh_many","load_in_chunks"])
def test_invalid_ttl(method):
    b=BulkCache(Backend())
    with pytest.raises(ValueError):getattr(b,method)([],lambda k:{},ttl=0)
def test_empty_refresh():
    assert BulkCache(Backend()).refresh_many([],lambda k:pytest.fail("loader called"))=={}
def test_null_hit():
    b=BulkCache(Backend());b.cache.data["a"]=None
    assert b.get_many(["a"],lambda k:pytest.fail("loader called"))=={"a":None}
def test_write_preflight():
    b=BulkCache(Backend())
    with pytest.raises(ValueError):b.put_many({"a":1,"b\n":2})
    assert b.cache.writes==[]
def test_chunk_bound():
    with pytest.raises(ValueError):BulkCache(Backend()).load_in_chunks([],lambda k:{},chunk_size=501)
