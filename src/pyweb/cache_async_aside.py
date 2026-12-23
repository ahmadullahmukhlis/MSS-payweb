import asyncio
import inspect
from contextlib import asynccontextmanager
from itertools import islice
_MISSING=object()

def _key(key):
    if not isinstance(key,str) or not 1<=len(key)<=512:raise ValueError('Invalid cache key')
    return key

def _ttl(ttl):
    if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError('Invalid TTL')
    return ttl

async def _invoke(fn,*args):
    result=fn(*args)
    if not inspect.isawaitable(result):raise TypeError('Async cache backend required')
    return await result

class AsyncCacheAside:
    def __init__(self,backend,*,max_keys=1000):
        if type(max_keys) is not int or not 1<=max_keys<=10000 or any(not callable(getattr(backend,name,None)) for name in ('get','put','forget')):raise ValueError('Invalid cache backend')
        self.backend=backend;self.max_keys=max_keys;self._locks={};self._loop=None;self._closed=False;self._hits=0;self._misses=0

    def key_scope(self,key):
        key=_key(key)
        @asynccontextmanager
        async def context():
            loop=asyncio.get_running_loop()
            if self._loop is None:self._loop=loop
            if self._loop is not loop or self._closed:raise RuntimeError('Cache scope unavailable')
            row=self._locks.get(key)
            if row is None:
                if len(self._locks)>=self.max_keys:raise OverflowError('Cache key concurrency budget exceeded')
                row=[asyncio.Lock(),0,None];self._locks[key]=row
            if row[2] is asyncio.current_task():raise RuntimeError('Recursive cache operation')
            row[1]+=1
            try:
                async with row[0]:
                    row[2]=asyncio.current_task()
                    try:yield
                    finally:row[2]=None
            finally:
                row[1]-=1
                if not row[1]:self._locks.pop(key,None)
        return context()

    async def get(self,key,default=None):
        async with self.key_scope(key):return await _invoke(self.backend.get,key,default)

    async def put(self,key,value,ttl=60):
        ttl=_ttl(ttl)
        async with self.key_scope(key):return await _invoke(self.backend.put,key,value,ttl)

    async def forget(self,key):
        async with self.key_scope(key):return await _invoke(self.backend.forget,key)

    async def remember(self,key,loader,*,ttl=60):
        ttl=_ttl(ttl)
        if not callable(loader):raise TypeError('Loader required')
        async with self.key_scope(key):
            value=await _invoke(self.backend.get,key,_MISSING)
            if value is not _MISSING:self._hits+=1;return value
            self._misses+=1;value=await _invoke(loader);await _invoke(self.backend.put,key,value,ttl);return value

    async def refresh(self,key,loader,*,ttl=60):
        ttl=_ttl(ttl)
        async with self.key_scope(key):
            value=await _invoke(loader);await _invoke(self.backend.put,key,value,ttl);return value

    async def pull(self,key,default=None):
        async with self.key_scope(key):
            value=await _invoke(self.backend.get,key,_MISSING)
            if value is _MISSING:return default
            await _invoke(self.backend.forget,key);return value

    async def remember_many(self,loaders,*,ttl=60,concurrency=8):
        ttl=_ttl(ttl)
        if not isinstance(loaders,dict) or len(loaders)>500 or type(concurrency) is not int or not 1<=concurrency<=32 or any(not callable(v) for v in loaders.values()):raise ValueError('Invalid cache batch')
        for key in loaders:_key(key)
        sem=asyncio.Semaphore(concurrency)
        async def load(key,fn):
            async with sem:return await self.remember(key,fn,ttl=ttl)
        async with asyncio.TaskGroup() as group:tasks={k:group.create_task(load(k,v)) for k,v in loaders.items()}
        return {k:t.result() for k,t in tasks.items()}

    def statistics(self):
        return {'hits':self._hits,'misses':self._misses,'active_keys':len(self._locks)}
