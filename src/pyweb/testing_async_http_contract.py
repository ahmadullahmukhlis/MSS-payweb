"""Ordered, strict outbound async HTTP contracts for application tests."""
from collections import deque
from dataclasses import dataclass
import json
import httpx

_METHODS={"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"}
_UNSET=object()

def _json(value):
    raw=json.dumps(value,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    if len(raw)>1048576:raise ValueError("JSON contract exceeds budget")
    return raw

@dataclass(frozen=True)
class AsyncRequestExpectation:
    method:str
    url:str
    status:int=200
    headers:tuple=()
    absent_headers:tuple=()
    body:bytes|None=None
    request_json:object=_UNSET
    response_json:object=_UNSET
    response_body:bytes|None=None
    response_headers:tuple=()
    failure:type|None=None

    def __post_init__(self):
        if self.method not in _METHODS or not isinstance(self.url,str) or len(self.url)>4096:
            raise ValueError("Invalid request identity")
        url=httpx.URL(self.url)
        if url.scheme not in ("http","https") or not url.host or url.fragment or url.username or url.password:
            raise ValueError("Expected absolute HTTP URL without credentials")
        object.__setattr__(self,"url",str(url))
        if type(self.status) is not int or not 200<=self.status<=599:raise ValueError("Invalid response status")
        for value in (self.headers,self.response_headers):
            if not isinstance(value,tuple) or len(value)>100 or any(not isinstance(row,tuple) or len(row)!=2 or any(not isinstance(v,str) or len(v)>4096 for v in row) for row in value):
                raise ValueError("Invalid headers")
            httpx.Headers(value)
        if not isinstance(self.absent_headers,tuple) or len(self.absent_headers)>100 or any(not isinstance(v,str) or not v or len(v)>128 for v in self.absent_headers):
            raise ValueError("Invalid absent headers")
        if {k.lower() for k,_ in self.headers}&{v.lower() for v in self.absent_headers}:raise ValueError("Conflicting header policy")
        for value in (self.body,self.response_body):
            if value is not None and (type(value) is not bytes or len(value)>1048576):raise ValueError("Invalid body")
        if self.body is not None and self.request_json is not _UNSET or self.response_body is not None and self.response_json is not _UNSET:
            raise ValueError("Conflicting body policy")
        for name in ("request_json","response_json"):
            value=getattr(self,name)
            if value is not _UNSET:object.__setattr__(self,name,_json(value))
        if self.failure is not None and (not isinstance(self.failure,type) or not issubclass(self.failure,httpx.TransportError)):
            raise ValueError("Expected transport error class")

class AsyncHttpContract:
    """Use the supplied client; never opens a real network connection.

    Strict global order, including duplicate query parameters. A mismatch
    does not consume an expectation. Reports intentionally omit payloads.
    """
    def __init__(self,expectations,*,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(expectations,(tuple,list)) or len(expectations)>maximum or any(not isinstance(e,AsyncRequestExpectation) for e in expectations):
            raise ValueError("Invalid expectation inventory")
        self._pending=deque(expectations)
        self._completed=[]
        self._mismatches=0
        self.client=httpx.AsyncClient(transport=httpx.MockTransport(self._handle),follow_redirects=False)

    async def _handle(self,request):
        if not self._pending:
            self._mismatches+=1
            raise AssertionError("Unexpected outbound request")
        row=self._pending[0]
        errors=[]
        if request.method!=row.method:errors.append("method")
        if str(request.url)!=row.url:errors.append("url")
        headers=request.headers
        expected=httpx.Headers(row.headers)
        for name in expected.keys():
            if headers.get_list(name)!=expected.get_list(name):errors.append("headers");break
        if any(name in headers for name in row.absent_headers):errors.append("absent_headers")
        if row.body is not None and request.content!=row.body:errors.append("body")
        if row.request_json is not _UNSET:
            try:
                from .http_json_body_strict import decode_strict_json
                actual=_json(decode_strict_json(request.content,max_bytes=1048576))
                if actual!=row.request_json:errors.append("json")
            except (ValueError,TypeError,UnicodeError,RecursionError):errors.append("json")
        if errors:
            self._mismatches+=1
            raise AssertionError("Outbound contract mismatch: "+", ".join(errors))
        self._pending.popleft()
        self._completed.append({"index":len(self._completed),"method":row.method,"status":None if row.failure else row.status,"transport_error":row.failure.__name__ if row.failure else None})
        if row.failure:raise row.failure("Scripted transport failure",request=request)
        response_headers=httpx.Headers(row.response_headers)
        content=row.response_body
        if row.response_json is not _UNSET:
            content=row.response_json
            if "content-type" not in response_headers:response_headers["content-type"]="application/json"
        return httpx.Response(row.status,headers=response_headers,content=content)

    def report(self):
        return {"completed":tuple(dict(v) for v in self._completed),"remaining":len(self._pending),"mismatches":self._mismatches}

    def verify(self):
        if self._pending or self._mismatches:raise AssertionError("Outbound contract not satisfied")
        return True

    async def close(self):await self.client.aclose()

    async def __aenter__(self):return self

    async def __aexit__(self,kind,value,tb):
        await self.close()
        if kind is None:self.verify()
