from dataclasses import dataclass
from itertools import islice
from collections.abc import Mapping
import json
import httpx

@dataclass(frozen=True)
class ExpectedRequest:
    method:str
    path:str
    response_status:int=200
    response_json:object=None
    headers:Mapping|None=None
    request_json:object=None
    match_json:bool=False

class ContractTransport(httpx.MockTransport):
    def __init__(self,expected):
        self.expected=list(islice(expected,1001))
        if len(self.expected)>1000:raise ValueError("Too many expectations")
        for row in self.expected:
            if not isinstance(row,ExpectedRequest) or not isinstance(row.method,str) or not row.method.isascii() or not row.method.isalpha() or row.method!=row.method.upper() or not isinstance(row.path,str) or not row.path.startswith("/") or type(row.response_status) is not int or not 100<=row.response_status<=599 or type(row.match_json) is not bool:raise ValueError("Invalid request contract")
            if row.headers is not None and (not isinstance(row.headers,Mapping) or len(row.headers)>100 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in row.headers.items())):raise ValueError("Invalid headers")
        super().__init__(self._respond)
    def _respond(self,request):
        if not self.expected:raise AssertionError("Unexpected outbound request")
        row=self.expected[0]
        if request.method!=row.method or request.url.path!=row.path:raise AssertionError("Outbound request contract mismatch")
        if row.headers is not None and any(request.headers.get(k)!=v for k,v in row.headers.items()):raise AssertionError("Outbound header mismatch")
        if row.match_json:
            try:
                actual=json.loads(request.content)
                same=json.dumps(actual,sort_keys=True,allow_nan=False)==json.dumps(row.request_json,sort_keys=True,allow_nan=False)
            except (ValueError,TypeError,RecursionError):same=False
            if not same:raise AssertionError("Outbound JSON mismatch")
        result=httpx.Response(row.response_status,json=row.response_json)
        self.expected.pop(0)
        return result
    def verify(self):
        if self.expected:raise AssertionError("Expected outbound requests not completed")

@dataclass(frozen=True)
class RequestContract(ExpectedRequest):
    query:tuple|None=None
    headers:tuple=()
    body:bytes|None=None

def validate_contract(row):
    if not isinstance(row,RequestContract) or not isinstance(row.method,str) or not row.method.isascii() or row.method!=row.method.upper() or not row.method.isalpha() or not isinstance(row.path,str) or not row.path.startswith("/") or "?" in row.path or type(row.response_status) is not int or not 100<=row.response_status<=599:raise ValueError("Invalid request contract")
    if type(row.match_json) is not bool:
        raise ValueError("Invalid JSON matching policy")
    if not isinstance(row.headers,tuple) or len(row.headers)>100 or any(
        not isinstance(pair,tuple) or len(pair)!=2 or any(not isinstance(v,str) for v in pair)
        for pair in row.headers):
        raise ValueError("Invalid headers")
    if row.query is not None and (not isinstance(row.query,tuple) or len(row.query)>1000 or any(
        not isinstance(pair,tuple) or len(pair)!=2 or any(not isinstance(v,str) for v in pair)
        for pair in row.query)):
        raise ValueError("Invalid query")
    if row.body is not None and not isinstance(row.body,bytes):
        raise ValueError("Expected bytes")
    return row

def contract_mismatches(row,request):
    validate_contract(row);errors=[]
    if request.method!=row.method:errors.append("method")
    if request.url.path!=row.path:errors.append("path")
    if row.query is not None and tuple(request.url.params.multi_items())!=row.query:errors.append("query")
    if any(request.headers.get(k)!=v for k,v in row.headers):errors.append("headers")
    if row.body is not None and request.content!=row.body:errors.append("body")
    if row.match_json:
        try:
            same=json.dumps(json.loads(request.content),sort_keys=True,allow_nan=False)==json.dumps(row.request_json,sort_keys=True,allow_nan=False)
        except (ValueError,TypeError,RecursionError):same=False
        if not same:errors.append("json")
    return tuple(errors)

def assert_contract(row,request):
    errors=contract_mismatches(row,request)
    if errors:raise AssertionError("Request contract mismatch: "+", ".join(errors))
    return True

def validate_contracts(rows):
    from itertools import islice
    rows=tuple(islice(rows,501))
    if len(rows)>500:raise ValueError("Too many contracts")
    return tuple(validate_contract(row) for row in rows)

class DetailedContractTransport(ContractTransport):
    def __init__(self,expected):
        self.completed=[]
        # Detailed contracts use ordered header pairs, not the mapping-based
        # ExpectedRequest schema. Validate them with their own contract policy.
        self.expected=list(validate_contracts(expected))
        httpx.MockTransport.__init__(self,self._respond)
    def _respond(self,request):
        if not self.expected:raise AssertionError("Unexpected outbound request")
        row=self.expected[0];assert_contract(row,request)
        self.expected.pop(0);self.completed.append((request.method,request.url.path))
        return httpx.Response(row.response_status,json=row.response_json)
    def report(self):
        return {"completed":tuple(self.completed),"remaining":len(self.expected)}

def verified_client(rows):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        transport=DetailedContractTransport(rows)
        with httpx.Client(transport=transport,base_url="http://test") as client:yield client
        transport.verify()
    return scope()

def assert_no_outbound():
    return verified_client(())

def remaining_contracts(transport):
    return tuple((row.method,row.path) for row in transport.expected)

def assert_completed(transport,sequence):
    transport.verify()
    if tuple(transport.completed)!=tuple(sequence):raise AssertionError("Unexpected completed sequence")
    return True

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
