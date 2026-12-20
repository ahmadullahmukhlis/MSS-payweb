"""Assert request query pairs, including duplicates, before mock responses."""
from dataclasses import dataclass
from itertools import islice
from collections import Counter
import httpx
@dataclass(frozen=True)
class QueryRequest:
    method:str
    path:str
    query:tuple=()
    status:int=200

class QueryContractTransport(httpx.MockTransport):
    def __init__(self,expected,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid limit")
        rows=list(islice(expected,maximum+1))
        if len(rows)>maximum: raise ValueError("Request inventory exceeded")
        for row in rows:
            if not isinstance(row,QueryRequest) or not isinstance(row.method,str) or not row.method.isalpha() or row.method!=row.method.upper() or not isinstance(row.path,str) or not row.path.startswith("/") or not isinstance(row.query,tuple) or len(row.query)>100 or any(not isinstance(p,tuple) or len(p)!=2 or any(not isinstance(v,str) for v in p) for p in row.query) or type(row.status) is not int or not 200<=row.status<=599:
                raise ValueError("Invalid request contract")
        self.expected=rows;self.position=0
        super().__init__(self._respond)
    def _respond(self,request):
        if self.position>=len(self.expected): raise AssertionError("Unexpected outbound request")
        row=self.expected[self.position]
        if request.method!=row.method or request.url.path!=row.path or Counter(request.url.params.multi_items())!=Counter(row.query):
            raise AssertionError("Outbound request contract mismatch")
        self.position+=1
        return httpx.Response(row.status)
    def verify(self):
        if self.position!=len(self.expected): raise AssertionError("Expected outbound requests not completed")
