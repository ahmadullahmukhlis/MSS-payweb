import pytest
from fastapi import FastAPI
from itertools import repeat
from pyweb.security_route_method_audit import unexpected_methods as audit
def app():
    a=FastAPI();b=FastAPI()
    a.add_api_route('/items',lambda:None,methods=['GET','POST','DELETE'])
    b.add_api_route('/items',lambda:None,methods=['PATCH'])
    a.mount('/child',b);return a
def run(approved=None,**kw):return audit(app(),approved={} if approved is None else approved,**kw)

def test_contract_1():
    assert run()==[('/items','DELETE'),('/items','POST')]

def test_contract_2():
    assert run({'/items':['POST']})==[('/items','DELETE')]

def test_contract_3():
    assert run({'/items':['DELETE','POST']})==[]

def test_contract_4():
    assert run(include_safe=True)==[('/items','DELETE'),('/items','GET'),('/items','POST')]

def test_contract_5():
    assert run({'/items':['GET','POST','DELETE']},include_safe=True)==[]

def test_contract_6():
    assert run(include_mounts=True)[0]==('/child/items','PATCH')

def test_contract_7():
    assert run({'/items':['POST','DELETE'],'/child/items':['PATCH']},include_mounts=True)==[]

def test_contract_8():
    with pytest.raises(ValueError):run({'/items':'POST'})

def test_contract_9():
    with pytest.raises(ValueError):run({'/items':repeat('POST')})

def test_contract_10():
    with pytest.raises(ValueError):run({'/items':['post']})
