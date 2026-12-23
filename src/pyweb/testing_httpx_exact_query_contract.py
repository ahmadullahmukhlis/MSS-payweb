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


def query_request(method,path,query=(),*,status=200):
    if not isinstance(query,(tuple,list)): raise ValueError('Expected query pairs')
    row=QueryRequest(method,path,tuple(tuple(v) for v in query),status);QueryContractTransport([row])
    return row


def query_request_from_url(method,url,*,status=200):
    p=httpx.URL(url)
    if p.scheme or p.host or not p.path.startswith('/') or p.path.startswith('//') or p.fragment: raise ValueError('Expected local URL')
    return query_request(method,p.path,p.params.multi_items(),status=status)


def query_contract_remaining(transport):
    if not isinstance(transport,QueryContractTransport): raise TypeError('Expected transport')
    return len(transport.expected)-transport.position


def query_contract_progress(transport):
    remaining=query_contract_remaining(transport)
    return {'completed':transport.position,'remaining':remaining,'total':len(transport.expected)}


def query_contract_next(transport):
    return transport.expected[transport.position] if query_contract_remaining(transport) else None


def query_contract_reset(transport):
    query_contract_remaining(transport);transport.position=0
    return transport


def query_contract_assert_consumed(transport,count):
    query_contract_remaining(transport)
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    if transport.position!=count: raise AssertionError('Unexpected request count')
    return True


def query_contract_client(expected,*,base_url='http://test'):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        transport=QueryContractTransport(expected)
        with httpx.Client(transport=transport,base_url=base_url) as client:
            yield client
            transport.verify()
    return scope()


def query_contract_run(expected,callback):
    from .orm_tools import sync_call
    with query_contract_client(expected) as client: return sync_call(callback,client)


def query_request_document(row):
    QueryContractTransport([row])
    return {'method':row.method,'path':row.path,'query':[list(v) for v in row.query],'status':row.status}

def query_request_with_status(row,status):
    QueryContractTransport([row])
    return query_request(row.method,row.path,row.query,status=status)

def query_request_with_pairs(row,pairs):
    QueryContractTransport([row])
    return query_request(row.method,row.path,pairs,status=row.status)

def query_request_add_pairs(row,pairs):
    if not isinstance(pairs,(list,tuple)): raise ValueError("Invalid pairs")
    return query_request_with_pairs(row,(*row.query,*pairs))

def query_request_without_keys(row,keys):
    if not isinstance(keys,(list,tuple)) or any(not isinstance(k,str) for k in keys): raise ValueError("Invalid keys")
    return query_request_with_pairs(row,[p for p in row.query if p[0] not in keys])

def query_request_from_document(document):
    if not isinstance(document,dict) or set(document)!={"method","path","query","status"}: raise ValueError("Invalid request document")
    return query_request(document["method"],document["path"],document["query"],status=document["status"])

def query_contract_documents(transport):
    query_contract_remaining(transport)
    return tuple(query_request_document(r) for r in transport.expected)

def query_contract_from_documents(documents):
    if not isinstance(documents,(tuple,list)) or len(documents)>1000: raise ValueError("Invalid request documents")
    return QueryContractTransport([query_request_from_document(d) for d in documents],maximum=1000)

def query_contract_assert_next(transport,expected):
    if query_contract_next(transport)!=expected: raise AssertionError("Next request differs")
    return expected

def query_contract_pending_documents(transport):
    query_contract_remaining(transport)
    return tuple(query_request_document(r) for r in transport.expected[transport.position:])

def query_contract_concat(*contracts):
    rows=[]
    for contract in contracts:
        query_contract_remaining(contract); rows.extend(contract.expected[contract.position:])
    return QueryContractTransport(rows,maximum=1000)
