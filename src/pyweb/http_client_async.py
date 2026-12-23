from dataclasses import dataclass,replace
from contextlib import asynccontextmanager
import asyncio
import json
import httpx
from .http_client import _origin,_path,_seconds

class AsyncServiceHttp:
    def __init__(self,base_url,*,client=None,headers=(),timeout=15):
        self.base=_origin(base_url);self.timeout_seconds=_seconds(timeout)
        self.headers=httpx.Headers(headers)
        if any(k in self.headers for k in ('host','proxy-authorization')):raise ValueError('Invalid service headers')
        if client is not None and not isinstance(client,httpx.AsyncClient):raise TypeError('AsyncClient required')
        self.client=client if client is not None else httpx.AsyncClient(follow_redirects=False,trust_env=False)
        self.owned=client is None

    def with_headers(self,headers):
        added=httpx.Headers(headers)
        if any(k in added for k in ('host','proxy-authorization')):raise ValueError('Host override denied')
        merged=httpx.Headers(self.headers);merged.update(added)
        return AsyncServiceHttp(self.base,client=self.client,headers=merged,timeout=self.timeout_seconds)

    def with_token(self,token):
        if not isinstance(token,str) or not 1<=len(token)<=4096 or any(ord(c)<=32 or ord(c)>=127 for c in token):raise ValueError('Invalid token')
        return self.with_headers({'Authorization':'Bearer '+token})

    def with_timeout(self,seconds):
        return AsyncServiceHttp(self.base,client=self.client,headers=self.headers,timeout=seconds)

    async def request(self,method,path,*,params=None,json=None,data=None,content=None):
        if method not in ('GET','HEAD','OPTIONS','POST','PUT','PATCH','DELETE'):raise ValueError('Invalid method')
        async with asyncio.timeout(self.timeout_seconds):
            return await self.client.request(method,self.base+_path(path),headers=self.headers,params=params,json=json,data=data,content=content,timeout=self.timeout_seconds,follow_redirects=False)

    def stream(self,path,*,params=None,maximum=1048576):
        if type(maximum) is not int or not 1<=maximum<=67108864:raise ValueError('Invalid response limit')
        url=self.base+_path(path)
        @asynccontextmanager
        async def opened():
            async with asyncio.timeout(self.timeout_seconds):
                async with self.client.stream('GET',url,params=params,headers=self.headers,timeout=self.timeout_seconds,follow_redirects=False) as response:
                    response.raise_for_status()
                    async def chunks():
                        total=0
                        async for chunk in response.aiter_bytes(65536):
                            total+=len(chunk)
                            if total>maximum:raise ValueError('Response exceeds budget')
                            yield chunk
                    yield response,chunks()
        return opened()

    async def get_bytes(self,path,**options):
        async with self.stream(path,**options) as (_,chunks):return b''.join([chunk async for chunk in chunks])

    async def get_json(self,path,**options):
        def pairs(rows):
            result=dict(rows)
            if len(result)!=len(rows):raise ValueError('Duplicate JSON keys')
            return result
        def invalid(value):raise ValueError('Invalid JSON constant')
        return json.loads(await self.get_bytes(path,**options),object_pairs_hook=pairs,parse_constant=invalid)

    async def get_many(self,paths,*,concurrency=4,maximum=1048576):
        from itertools import islice
        if isinstance(paths,(str,bytes)) or type(concurrency) is not int or not 1<=concurrency<=32:raise ValueError('Invalid request batch')
        rows=tuple(islice(paths,101))
        if len(rows)>100 or len(set(rows))!=len(rows):raise ValueError('Invalid path batch')
        for path in rows:_path(path)
        sem=asyncio.Semaphore(concurrency)
        async def get(path):
            async with sem:return await self.get_json(path,maximum=maximum)
        async with asyncio.TaskGroup() as group:tasks={p:group.create_task(get(p)) for p in rows}
        return {p:t.result() for p,t in tasks.items()}

    async def close(self):
        if self.owned:await self.client.aclose()
