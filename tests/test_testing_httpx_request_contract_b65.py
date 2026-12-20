import pytest
import httpx
from itertools import repeat
from pyweb.testing_httpx_request_contract import ContractTransport,ExpectedRequest
def setup(**kw):
    t=ContractTransport([ExpectedRequest('POST','/x',**kw)]);return t,httpx.Client(transport=t)

def test_contract_1():
    t,c=setup(headers={'X-Key':'a'});assert c.post('https://example.org/x',headers={'x-key':'a'}).status_code==200;t.verify();c.close()

def test_contract_2():
    t,c=setup(headers={'X-Key':'a'})
    with pytest.raises(AssertionError):c.post('https://example.org/x')
    assert len(t.expected)==1;c.close()

def test_contract_3():
    t,c=setup(match_json=True,request_json={'x':1});assert c.post('https://example.org/x',json={'x':1}).status_code==200;c.close()

def test_contract_4():
    t,c=setup(match_json=True,request_json={'x':1})
    with pytest.raises(AssertionError):c.post('https://example.org/x',json={'x':True})
    assert len(t.expected)==1;c.close()

def test_contract_5():
    t,c=setup(match_json=True)
    with pytest.raises(AssertionError):c.post('https://example.org/x',content=b'bad')
    assert len(t.expected)==1;c.close()

def test_contract_6():
    t,c=setup(match_json=True);assert c.post('https://example.org/x',content=b'null').status_code==200;c.close()

def test_contract_7():
    with pytest.raises(ValueError):ContractTransport(repeat(ExpectedRequest('GET','/x')))

def test_contract_8():
    with pytest.raises(ValueError):ContractTransport([ExpectedRequest('get','/x')])

def test_contract_9():
    with pytest.raises(ValueError):ContractTransport([ExpectedRequest('GET','/x',response_status=True)])

def test_contract_10():
    with pytest.raises(ValueError):ContractTransport([ExpectedRequest('GET','/x',match_json=1)])
