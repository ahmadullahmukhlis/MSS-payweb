import asyncio
import pytest
from pyweb import cache_async_aside as m
class Backend:
    def __init__(self):self.values={}
    async def get(self,key,default=None):return self.values.get(key,default)
    async def put(self,key,value,ttl):self.values[key]=value
    async def forget(self,key):return self.values.pop(key,None)
def run(coro):return asyncio.run(coro)

def test_init():
    with pytest.raises(ValueError):m.AsyncCacheAside(None)

def test_key_scope():
    async def check():
        c=m.AsyncCacheAside(Backend())
        async with c.key_scope('a'):
            with pytest.raises(RuntimeError):
                async with c.key_scope('a'):pass
        assert not c._locks
    run(check())

def test_get():
    async def check():assert await m.AsyncCacheAside(Backend()).get('x',7)==7
    run(check())

def test_put():
    async def check():
        c=m.AsyncCacheAside(Backend());await c.put('x',None);assert await c.get('x',7) is None
    run(check())

def test_forget():
    async def check():
        c=m.AsyncCacheAside(Backend());await c.put('x',1);await c.forget('x');assert await c.get('x') is None
    run(check())

def test_remember():
    async def check():
        c=m.AsyncCacheAside(Backend());calls=[]
        async def load():calls.append(1);await asyncio.sleep(.001);return 7
        assert await asyncio.gather(*[c.remember('x',load) for _ in range(5)])==[7]*5 and len(calls)==1
    run(check())

def test_refresh():
    async def check():
        c=m.AsyncCacheAside(Backend());await c.put('x',1)
        async def load():return 2
        assert await c.refresh('x',load)==2 and await c.get('x')==2
    run(check())

def test_pull():
    async def check():
        c=m.AsyncCacheAside(Backend());await c.put('x',1);assert await c.pull('x')==1 and await c.get('x') is None
    run(check())

def test_remember_many():
    async def check():
        c=m.AsyncCacheAside(Backend())
        async def load():return 1
        assert await c.remember_many({'a':load,'b':load})=={'a':1,'b':1}
    run(check())

def test_statistics():
    assert m.AsyncCacheAside(Backend()).statistics()=={'hits':0,'misses':0,'active_keys':0}
