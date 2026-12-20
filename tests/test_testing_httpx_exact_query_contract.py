import pytest
import httpx
from pyweb.testing_httpx_exact_query_contract import QueryContractTransport,QueryRequest
def transport(query=(),**kw): return QueryContractTransport([QueryRequest('GET','/items',query,**kw)])
def request(t,path='/items',method='GET'):
    with httpx.Client(transport=t,base_url='https://example.test') as c: return c.request(method,path)

def test_exact():
    t=transport((('a','1'),));assert request(t,'/items?a=1').status_code==200;t.verify()

def test_order_independent():
    t=transport((('a','1'),('b','2')));request(t,'/items?b=2&a=1');t.verify()

def test_duplicates():
    t=transport((('a','1'),('a','2')));request(t,'/items?a=1&a=2');t.verify()

def test_extra():
    with pytest.raises(AssertionError): request(transport(),'/items?x=1')

def test_missing():
    with pytest.raises(AssertionError): request(transport((('a','1'),)))

def test_method():
    with pytest.raises(AssertionError): request(transport(),method='POST')

def test_path():
    with pytest.raises(AssertionError): request(transport(),'/other')

def test_status():
    assert request(transport(status=503)).status_code==503

def test_unconsumed():
    with pytest.raises(AssertionError): transport().verify()

def test_unexpected():
    with pytest.raises(AssertionError): request(QueryContractTransport([]))
