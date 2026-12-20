import pytest
from fastapi import FastAPI,Depends
from itertools import repeat
from pyweb.security_route_authentication_audit import unprotected_routes as audit
def auth():return True
def nested(value=Depends(auth)):return value
def app():
    a=FastAPI();child=FastAPI()
    a.add_api_route('/open',lambda:None,methods=['GET'])
    a.add_api_route('/secure',lambda:None,dependencies=[Depends(auth)])
    a.add_api_route('/nested',lambda:None,dependencies=[Depends(nested)])
    child.add_api_route('/open',lambda:None,methods=['POST'])
    child.add_api_route('/secure',lambda:None,dependencies=[Depends(auth)])
    a.mount('/child',child)
    return a
def run(**kw):return audit(app(),authentication=[auth],**kw)

def test_contract_1():
    assert run()==[('GET','/open')]

def test_contract_2():
    assert run(include_mounts=True)==[('GET','/open'),('POST','/child/open')]

def test_contract_3():
    assert run(public=[('GET','/open')])==[]

def test_contract_4():
    assert run(public=[('POST','/open')])==[('GET','/open')]

def test_contract_5():
    assert run(include_mounts=True,public=[('POST','/child/open')])==[('GET','/open')]

def test_contract_6():
    assert run(public=[['GET','/open']])==[]

def test_contract_7():
    with pytest.raises(ValueError):audit(app(),authentication=[])

def test_contract_8():
    with pytest.raises(ValueError):audit(app(),authentication=repeat(auth))

def test_contract_9():
    with pytest.raises(ValueError):run(public=['GET'])

def test_contract_10():
    with pytest.raises(ValueError):run(include_mounts=1)
