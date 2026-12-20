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
