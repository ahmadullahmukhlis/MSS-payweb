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
    return row

def contract_mismatches(row,request):
    validate_contract(row);errors=[]
    if request.method!=row.method:errors.append("method")
    if request.url.path!=row.path:errors.append("path")
    if row.query is not None and tuple(request.url.params.multi_items())!=row.query:errors.append("query")
    if any(request.headers.get(k)!=v for k,v in row.headers):errors.append("headers")
    if row.body is not None and request.content!=row.body:errors.append("body")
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
        super().__init__(validate_contracts(expected))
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
