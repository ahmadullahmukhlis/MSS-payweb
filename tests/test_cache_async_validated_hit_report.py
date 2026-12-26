import asyncio
import pytest
from pyweb.cache_bulk_read_through import AsyncBulkCache

class Backend:
    def __init__(self):self.calls=0
    async def get_many(self,keys):
        self.calls+=1
        return {key:v for key,v in {"a":1,"b":None}.items() if key in keys}
    async def put_many(self,*args,**kwargs):raise AssertionError("Read-only inspection")

def test_report_and_authorization():
    backend=Backend()
    cache=AsyncBulkCache(backend)
    async def validate(key,value):return value is not None
    report=asyncio.run(cache.inspect(["a","b","c"],validate=validate))
    assert report=={"hits":{"a":1},"invalid":("b",),"missing":("c",),"complete":False}
    with pytest.raises(PermissionError):
        asyncio.run(cache.inspect(["a","b"],validate=validate,actor="owner",authorize=lambda actor,key:key=="a"))
    assert backend.calls==1
