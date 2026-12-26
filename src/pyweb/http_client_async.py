from dataclasses import dataclass,replace
from contextlib import asynccontextmanager
import asyncio
import json
import httpx
from .http_client import _origin,_path,_seconds
from .http_json_body_strict import decode_strict_json,validate_json_limit
from .http_response_stream_budget import bounded_async_chunks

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
        if not isinstance(method,str) or method.upper() not in ('GET','HEAD','OPTIONS','POST','PUT','PATCH','DELETE'):
            raise ValueError('Invalid method')
        method=method.upper()
        if sum(value is not None for value in (json,data,content))>1:
            raise ValueError('Select one request body format')
        async with asyncio.timeout(self.timeout_seconds):
            return await self.client.request(method,self.base+_path(path),headers=self.headers,params=params,json=json,data=data,content=content,timeout=self.timeout_seconds,follow_redirects=False)

    def stream(self,path,*,params=None,maximum=1048576,max_chunks=100000):
        """Stream identity-encoded bytes; reject mismatched framing on exhaustion."""
        if type(maximum) is not int or not 1<=maximum<=67108864:
            raise ValueError('Invalid response limit')
        if type(max_chunks) is not int or not 1<=max_chunks<=1000000:
            raise ValueError('Invalid chunk limit')
        url=self.base+_path(path)
        headers=httpx.Headers(self.headers)
        headers["Accept-Encoding"]="identity"
        @asynccontextmanager
        async def opened():
            async with asyncio.timeout(self.timeout_seconds):
                async with self.client.stream('GET',url,params=params,headers=headers,
                        timeout=self.timeout_seconds,follow_redirects=False) as response:
                    response.raise_for_status()
                    codings=response.headers.get_list("content-encoding")
                    if codings and [v.strip().lower() for v in codings]!=["identity"]:
                        raise ValueError("Unsupported response encoding")
                    lengths=response.headers.get_list("content-length")
                    if len(lengths)>1 or lengths and (not lengths[0].isascii()
                            or not lengths[0].isdecimal() or len(lengths[0])>20):
                        raise ValueError("Invalid response length")
                    expected=int(lengths[0]) if lengths else None
                    if lengths and "transfer-encoding" in response.headers:
                        raise ValueError("Conflicting response framing")
                    if expected is not None and expected>maximum:
                        raise ValueError("Response exceeds budget")
                    async def chunks():
                        total=0
                        # Mock transports may provide already-buffered content.
                        async def raw():
                            if response.is_stream_consumed:
                                yield response.content
                            else:
                                async for chunk in response.aiter_raw():
                                    yield chunk
                        async for chunk in bounded_async_chunks(raw(),
                                max_bytes=maximum,max_chunks=max_chunks):
                            total+=len(chunk)
                            if expected is not None and total>expected:
                                raise ValueError("Response length mismatch")
                            yield chunk
                        if expected is not None and total!=expected:
                            raise ValueError("Response length mismatch")
                    iterator=chunks()
                    try:yield response,iterator
                    finally:await iterator.aclose()
        return opened()

    async def get_bytes(self,path,**options):
        body=bytearray()
        async with self.stream(path,**options) as (_,chunks):
            async for chunk in chunks:
                body.extend(chunk)
        return bytes(body)

    async def get_json(self,path,**options):
        maximum=validate_json_limit(options.get("maximum",1048576))
        value=decode_strict_json(await self.get_bytes(path,**options),max_bytes=maximum)
        # Reject escaped, unpaired UTF-16 surrogates as well.
        json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
        return value

    async def get_verified(self,path,expected_sha256,**options):
        import hashlib,hmac,re
        if not isinstance(expected_sha256,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",expected_sha256):
            raise ValueError("Invalid SHA-256 digest")
        value=await self.get_bytes(path,**options)
        if not hmac.compare_digest(hashlib.sha256(value).hexdigest(),expected_sha256.lower()):
            raise ValueError("Response digest mismatch")
        return value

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

    async def __aenter__(self):
        if self.client.is_closed:
            raise RuntimeError("HTTP client closed")
        return self

    async def __aexit__(self,exc_type,exc,tb):
        await self.close()

    def without_headers(self,*names):
        import re
        if len(names)>128 or any(not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_|~-]{1,128}",name) for name in names):
            raise ValueError("Invalid header selection")
        headers=httpx.Headers(self.headers)
        for name in names:
            if name in headers:
                del headers[name]
        return AsyncServiceHttp(self.base,client=self.client,headers=headers,timeout=self.timeout_seconds)

    def accept_json(self):
        return self.with_headers({"Accept":"application/json"})

    def accept_text(self):
        return self.with_headers({"Accept":"text/plain"})

    async def get_text(self,path,*,encoding="utf-8",**options):
        if encoding not in ("utf-8","ascii","latin-1"):
            raise ValueError("Unsupported text encoding")
        return (await self.get_bytes(path,**options)).decode(encoding,errors="strict")

    async def close(self):
        if self.owned and not self.client.is_closed:
            await self.client.aclose()

    async def get(self,path,**options):
        return await self.request("GET",path,**options)

    async def post(self,path,**options):
        return await self.request("POST",path,**options)

    async def put(self,path,**options):
        return await self.request("PUT",path,**options)

    async def patch(self,path,**options):
        return await self.request("PATCH",path,**options)

    async def delete(self,path,**options):
        return await self.request("DELETE",path,**options)

    async def head(self,path,**options):
        return await self.request("HEAD",path,**options)

    async def options(self,path,**options):
        return await self.request("OPTIONS",path,**options)

    async def request_checked(self,method,path,**options):
        response=await self.request(method,path,**options)
        response.raise_for_status()
        return response

    async def get_object(self,path,**options):
        result=await self.get_json(path,**options)
        if not isinstance(result,dict):raise ValueError("Expected JSON object")
        return result

    async def get_array(self,path,**options):
        result=await self.get_json(path,**options)
        if not isinstance(result,list):raise ValueError("Expected JSON array")
        return result

    async def retry_request(self, method, path, **options):
        """Execute a replay-safe request with an explicit retry policy."""
        from .http_client_retry_async import retry_request
        return await retry_request(self, method, path, **options)
