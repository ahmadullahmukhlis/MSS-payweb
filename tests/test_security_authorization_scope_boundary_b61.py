import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from itertools import repeat
from fastapi import HTTPException
from pyweb.security_authorization_scope_boundary import require_scopes
@contextmanager
def tx():yield None
auth=SimpleNamespace(current_user=lambda:None,db=SimpleNamespace(transaction=tx))
user={'id':1}
def run(values,*required):return require_scopes(auth,lambda s,u:values,*required)(user)

def test_contract_1():
    assert run(['read'],'read') is user

def test_contract_2():
    assert run(['read','write'],'read','write') is user

def test_contract_3():
    with pytest.raises(HTTPException):run(['read'],'write')

def test_contract_4():
    with pytest.raises(HTTPException):run('read','read')

def test_contract_5():
    with pytest.raises(HTTPException):run([1],'read')

def test_contract_6():
    with pytest.raises(HTTPException):run(repeat('read'),'read')

def test_contract_7():
    with pytest.raises(HTTPException):run(['READ'],'read')

def test_contract_8():
    with pytest.raises(ValueError):run([], 'bad scope')

def test_contract_9():
    with pytest.raises(ValueError):require_scopes(auth,None,'read')

def test_contract_10():
    with pytest.raises(ValueError):require_scopes(auth,lambda s,u:[])
