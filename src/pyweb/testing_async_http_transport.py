from collections import defaultdict,deque
from copy import deepcopy
from urllib.parse import urlsplit
import httpx
import asyncio
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class StreamScript:
    chunks: tuple
    status: int
    headers: tuple
    delay: float
    fail_after: int | None

class ScriptedAsyncStream(httpx.AsyncByteStream):
    def __init__(self,script):
        self.script=script
        self.yielded=0
        self.closed=False
        self.started=False
    async def __aiter__(self):
        if self.started or self.closed:raise RuntimeError('Stream unavailable')
        self.started=True
        for index,chunk in enumerate(self.script.chunks):
            if index==self.script.fail_after:raise httpx.ReadError('Scripted stream failure')
            if self.script.delay:await asyncio.sleep(self.script.delay)
            self.yielded+=1
            yield chunk
        if self.script.fail_after==len(self.script.chunks):raise httpx.ReadError('Scripted stream failure')
    async def aclose(self):self.closed=True

class AsyncHttpFake:
    def __init__(self,base_url="https://example.test"):
        parsed=urlsplit(base_url)
        if parsed.scheme!="https" or not parsed.netloc or parsed.path not in ("","/") or parsed.query or parsed.fragment:raise ValueError("Invalid base URL")
        self.base_url=base_url.rstrip("/")
        self.routes=defaultdict(deque)
        self.requests=[]
        self.streams=[]
        self.client=httpx.AsyncClient(base_url=self.base_url,transport=httpx.MockTransport(self._handle),follow_redirects=False)
    def respond(self,method,path,*,status=200,json=None,content=None,headers=None):
        if method.upper() not in ("GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS") or not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or type(status) is not int or not 200<=status<=599 or json is not None and content is not None:raise ValueError("Invalid response script")
        self.routes[(method.upper(),self.base_url+path)].append((status,deepcopy(json),content,dict(headers or {})))
        return self
    def fail(self,method,path,exception):
        if not isinstance(exception,httpx.TransportError):raise TypeError("Expected transport error")
        if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Invalid path")
        self.routes[(method.upper(),self.base_url+path)].append(exception)
        return self
    async def _handle(self,request):
        await request.aread()
        self.requests.append(request)
        key=request.method,str(request.url)
        if not self.routes.get(key):raise AssertionError("Unexpected HTTP request")
        value=self.routes[key].popleft()
        if isinstance(value,Exception):raise value
        if isinstance(value,StreamScript):
            stream=ScriptedAsyncStream(value)
            self.streams.append(stream)
            return httpx.Response(value.status,headers=list(value.headers),stream=stream)
        status,json,content,headers=value
        if json is not None:return httpx.Response(status,json=json,headers=headers)
        return httpx.Response(status,content=content,headers=headers)
    def matching(self,method,path):
        return tuple(r for r in self.requests if r.method==method.upper() and str(r.url)==self.base_url+path)
    def assert_requested(self,method,path,count=1):
        if len(self.matching(method,path))!=count:raise AssertionError("Unexpected request count")
    def assert_sequence(self,*expected):
        if tuple((r.method,r.url.raw_path.decode()) for r in self.requests)!=expected:raise AssertionError("Unexpected request sequence")
    def assert_json(self,method,path,expected):
        import json
        rows=self.matching(method,path)
        if not rows or json.loads(rows[-1].content)!=expected:raise AssertionError("Unexpected JSON request")
    def assert_header(self,method,path,name,expected):
        rows=self.matching(method,path)
        if not rows or rows[-1].headers.get(name)!=expected:raise AssertionError("Unexpected request header")
    def assert_consumed(self):
        if any(self.routes.values()):raise AssertionError("Unused scripted responses")
    async def close(self):
        await self.client.aclose()
    async def __aenter__(self):
        return self
    async def __aexit__(self,*exc):
        await self.close()


    def request_count(self):
        return len(self.requests)

    def pending_count(self):
        return sum(len(queue) for queue in self.routes.values())

    def assert_not_requested(self,method,path):
        self.assert_requested(method,path,0)

    def assert_no_requests(self):
        if self.requests:raise AssertionError("Unexpected HTTP requests")

    def assert_body(self,method,path,expected):
        if not isinstance(expected,bytes):raise TypeError("Expected bytes")
        rows=self.matching(method,path)
        if not rows or rows[-1].content!=expected:raise AssertionError("Unexpected request body")

    def assert_query(self,method,path,expected):
        """Check decoded query pairs including duplicate keys, in request order."""
        if not isinstance(path,str) or not path.startswith("/") or "?" in path or "#" in path:
            raise ValueError("Expected path without query")
        if not isinstance(expected,(list,tuple)) or any(not isinstance(row,(list,tuple)) or len(row)!=2 or any(not isinstance(v,str) for v in row) for row in expected):
            raise ValueError("Expected query pairs")
        rows=[r for r in self.requests if r.method==method.upper()
              and str(r.url.copy_with(query=None))==self.base_url+path]
        if not rows or rows[-1].url.params.multi_items()!=[tuple(v) for v in expected]:
            raise AssertionError("Unexpected query parameters")

    def assert_header_absent(self,method,path,name):
        rows=self.matching(method,path)
        if not rows or name in rows[-1].headers:raise AssertionError("Unexpected request header")

    def assert_all_json(self,method,path,expected):
        from .http_json_body_strict import decode_strict_json
        if not isinstance(expected,(list,tuple)):raise TypeError("Expected request sequence")
        rows=self.matching(method,path)
        if len(rows)!=len(expected) or any(decode_strict_json(r.content,max_bytes=1048576)!=value for r,value in zip(rows,expected)):
            raise AssertionError("Unexpected JSON request sequence")

    def assert_pending(self,method,path,count):
        if type(count) is not int or count<0:raise ValueError("Invalid count")
        if len(self.routes.get((method.upper(),self.base_url+path),()))!=count:
            raise AssertionError("Unexpected pending response count")

    def reset_requests(self):
        """Clear request history without discarding unconsumed scripts."""
        self.requests.clear()

    def respond_stream(self,method,path,chunks,*,status=200,headers=None,delay=0,fail_after=None):
        """Queue an immutable stream script with a per-response byte budget."""
        from itertools import islice
        if not isinstance(method,str) or method.upper() not in ("GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS") or not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or type(status) is not int or not 200<=status<=599:
            raise ValueError("Invalid response script")
        if type(delay) not in (int,float) or not math.isfinite(delay) or not 0<=delay<=10:
            raise ValueError("Invalid stream delay")
        if not isinstance(chunks,(list,tuple)) or len(chunks)>10000 or any(type(v) is not bytes for v in chunks) or sum(map(len,chunks))>16777216:
            raise ValueError("Invalid stream payload")
        if fail_after is not None and (type(fail_after) is not int or not 0<=fail_after<=len(chunks)):
            raise ValueError("Invalid stream failure position")
        h=tuple(httpx.Headers(headers or {}).multi_items())
        self.routes[(method.upper(),self.base_url+path)].append(StreamScript(tuple(chunks),status,h,delay,fail_after))
        return self

    def stream_report(self):
        return tuple({"started":s.started,"chunks":s.yielded,"closed":s.closed} for s in self.streams)

    def assert_streams_closed(self):
        if any(not s.closed for s in self.streams):raise AssertionError("Unclosed scripted HTTP stream")

    def assert_stream_chunks(self,index,count):
        if type(index) is not int or not 0<=index<len(self.streams) or type(count) is not int or count<0:raise ValueError("Invalid stream assertion")
        if self.streams[index].yielded!=count:raise AssertionError("Unexpected streamed chunk count")
