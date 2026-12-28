import asyncio
import threading
import pytest
from pyweb.cache_bulk_read_through import BulkCache,AsyncBulkCache,async_bulk_call,async_bulk_validate,bulk_selective_refresh,bulk_validate_values

class Backend:
    def __init__(self):self.data={};self.writes=[]
    def get(self,k,default):return self.data.get(k,default)
    def put(self,k,v,ttl):self.data[k]=v;self.writes.append((k,v))

def test_key_admission_consistent():
    b=BulkCache(Backend())
    for keys in ({"a":1},["a\n"],None):
        with pytest.raises(ValueError):b.validate_keys(keys)
        with pytest.raises(ValueError):AsyncBulkCache.keys(keys)
    assert b.validate_keys(["a","a"])==("a",)
    assert b.put_many({"a":1})==1

def test_validated_snapshot_protects_later_values():
    source={"a":1,"b":2}
    def validator(k,v):
        if k=="a":source["b"]=99
        return v in (1,2)
    assert bulk_validate_values(source,("a","b"),validator)=={"a":1,"b":2}

def test_selective_refresh_reloads_invalid_hits():
    b=BulkCache(Backend());b.put_many({"a":"bad","b":2})
    result=bulk_selective_refresh(b,["a","b"],lambda keys:dict.fromkeys(keys,1),lambda *_:False,validate=lambda k,v:type(v) is int)
    assert result=={"a":1,"b":2}

def test_nonboolean_refresh_decision_rejected():
    b=BulkCache(Backend());b.put_many({"a":1})
    with pytest.raises(TypeError):bulk_selective_refresh(b,["a"],lambda _:pytest.fail("loader"),lambda *_:1,validate=lambda *_:True)

def test_async_sync_callback_off_event_loop():
    async def check():
        current=threading.get_ident()
        assert await async_bulk_call(lambda _:threading.get_ident()!=current,()) is True
    asyncio.run(check())

def test_async_empty_validator_required_and_snapshot():
    async def check():
        with pytest.raises(TypeError):await async_bulk_validate({},(),None)
        source={"a":1,"b":2}
        async def validate(k,v):
            if k=="a":source["b"]=99
            return v in (1,2)
        assert await async_bulk_validate(source,("a","b"),validate)=={"a":1,"b":2}
    asyncio.run(check())
