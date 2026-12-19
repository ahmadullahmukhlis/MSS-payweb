from dataclasses import dataclass
import httpx
@dataclass(frozen=True)
class ExpectedRequest:
    method:str
    path:str
    response_status:int=200
    response_json:object=None
class ContractTransport(httpx.MockTransport):
    def __init__(self,expected):
        self.expected=list(expected)
        super().__init__(self._respond)
    def _respond(self,request):
        if not self.expected:raise AssertionError("Unexpected outbound request")
        row=self.expected[0]
        if request.method!=row.method or request.url.path!=row.path:raise AssertionError("Outbound request contract mismatch")
        self.expected.pop(0)
        return httpx.Response(row.response_status,json=row.response_json)
    def verify(self):
        if self.expected:raise AssertionError("Expected outbound requests not completed")

@dataclass(frozen=True)
class RequestExpectation:
    method:str
    url:str
    headers:tuple=()
    body:bytes|None=None
    response_status:int=200
    response_json:object=None
    def __post_init__(self):
        if self.method not in ("GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS") or not isinstance(self.url,str) or not httpx.URL(self.url).is_absolute_url:raise ValueError("Invalid expectation")
        if type(self.response_status) is not int or not 100<=self.response_status<=599:raise ValueError("Invalid status")
        if self.body is not None and not isinstance(self.body,bytes):raise ValueError("Expected bytes")
        if not isinstance(self.headers,tuple) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in self.headers):raise ValueError("Invalid headers")

def match_request(request,expected):
    if request.method!=expected.method or request.url!=httpx.URL(expected.url):return False
    if any(request.headers.get(k)!=v for k,v in expected.headers):return False
    return expected.body is None or request.content==expected.body

def request_metadata(request):
    return {"method":request.method,"scheme":request.url.scheme,"host":request.url.host,"port":request.url.port}

class StrictContractTransport(httpx.MockTransport):
    def __init__(self,expected):
        from itertools import islice
        from threading import Lock
        rows=tuple(islice(expected,1001))
        if len(rows)>1000 or any(not isinstance(r,RequestExpectation) for r in rows):raise ValueError("Invalid expectations")
        self._pending=list(rows);self._seen=[];self._lock=Lock()
        super().__init__(self._respond)
    def _respond(self,request):
        with self._lock:
            if not self._pending or not match_request(request,self._pending[0]):raise AssertionError("Outbound request mismatch")
            row=self._pending[0];response=httpx.Response(row.response_status,json=row.response_json)
            self._pending.pop(0);self._seen.append(request_metadata(request))
            return response
    def verify(self):
        with self._lock:
            if self._pending:raise AssertionError("Unfulfilled requests")
    def report(self):
        with self._lock:return {"completed":len(self._seen),"remaining":len(self._pending),"requests":tuple(dict(r) for r in self._seen)}

from contextlib import contextmanager
@contextmanager
def contract_client(expected):
    transport=StrictContractTransport(expected)
    with httpx.Client(transport=transport,follow_redirects=False) as client:
        yield client,transport
        transport.verify()

from contextlib import asynccontextmanager
@asynccontextmanager
async def async_contract_client(expected):
    transport=StrictContractTransport(expected)
    async with httpx.AsyncClient(transport=transport,follow_redirects=False) as client:
        yield client,transport
        transport.verify()

def require_completed(transport,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    report=transport.report()
    if report["completed"]!=count or report["remaining"]:raise AssertionError("Unexpected request count")
    return report

def method_counts(transport):
    from collections import Counter
    return dict(Counter(r["method"] for r in transport.report()["requests"]))

def require_hosts(transport,hosts):
    if not isinstance(hosts,(tuple,list)) or any(not isinstance(h,str) or not h for h in hosts):raise ValueError("Invalid hosts")
    if any(r["host"] not in hosts for r in transport.report()["requests"]):raise AssertionError("Unexpected host")
    return True

def json_expectation(method,url,payload,*,response_json=None,response_status=200):
    import json
    body=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    return RequestExpectation(method,url,(("content-type","application/json"),),body,response_status,response_json)
