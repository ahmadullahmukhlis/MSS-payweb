from collections import defaultdict,deque
from copy import deepcopy
from urllib.parse import urlsplit
import httpx

class AsyncHttpFake:
    def __init__(self,base_url="https://example.test"):
        parsed=urlsplit(base_url)
        if parsed.scheme!="https" or not parsed.netloc or parsed.path not in ("","/") or parsed.query or parsed.fragment:raise ValueError("Invalid base URL")
        self.base_url=base_url.rstrip("/")
        self.routes=defaultdict(deque)
        self.requests=[]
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
