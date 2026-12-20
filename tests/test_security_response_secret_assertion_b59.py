import pytest
from itertools import repeat
import httpx
from pyweb.security_response_secret_assertion import assert_no_secrets as check
def res(body=b'ok',**kw):return httpx.Response(200,content=body,**kw)

def test_contract_1():
    r=res();assert check(r,['synthetic']) is r

def test_contract_2():
    with pytest.raises(AssertionError):check(res(b'synthetic'),['synthetic'])

def test_contract_3():
    with pytest.raises(AssertionError):check(res(headers={'X-Test':'synthetic'}),['synthetic'])

def test_contract_4():
    assert check(res(b'a%20b'),['a b'])

def test_contract_5():
    with pytest.raises(AssertionError):check(res(b'a%20b'),['a b'],encoded=True)

def test_contract_6():
    with pytest.raises(AssertionError):check(res(b'YWJj'),['abc'],encoded=True)

def test_contract_7():
    with pytest.raises(ValueError):check(res(),[''])

def test_contract_8():
    with pytest.raises(ValueError):check(res(),'synthetic')

def test_contract_9():
    with pytest.raises(ValueError):check(res(),repeat('synthetic'))

def test_contract_10():
    with pytest.raises(ValueError):check(res(),[],encoded=1)
