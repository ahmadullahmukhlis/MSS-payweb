import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from fastapi import HTTPException
from pyweb.security_policy_denial_observer import audited_authorization as audit
@contextmanager
def transaction():yield 'session'
auth=SimpleNamespace(current_user=lambda:None,db=SimpleNamespace(transaction=transaction))
user={'id':1,'private':'secret'}
def run(policy,record,**kw):return audit(auth,policy,record,action='read',**kw)(user)
def fail(event):raise RuntimeError('observer')

def test_contract_1():
    assert run(lambda s,u:True,fail) is user

def test_contract_2():
    events=[]
    with pytest.raises(HTTPException) as e:run(lambda s,u:False,events.append)
    assert e.value.status_code==403 and events==[{'user_id':1,'action':'read','result':'denied'}]

def test_contract_3():
    with pytest.raises(HTTPException):run(lambda s,u:1,lambda e:None)

def test_contract_4():
    with pytest.raises(RuntimeError):run(lambda s,u:False,fail)

def test_contract_5():
    with pytest.raises(HTTPException) as e:run(lambda s,u:False,fail,isolate_observer=True)
    assert e.value.status_code==403

def test_contract_6():
    assert run(lambda s,u:s=='session' and u is user,fail) is user

def test_contract_7():
    with pytest.raises(ValueError):audit(auth,lambda s,u:True,fail,action=' ')

def test_contract_8():
    with pytest.raises(ValueError):audit(auth,lambda s,u:True,fail,action='a'+chr(10))

def test_contract_9():
    with pytest.raises(ValueError):audit(auth,lambda s,u:True,fail,action='x'*201)

def test_contract_10():
    with pytest.raises(ValueError):audit(auth,lambda s,u:True,fail,action='read',isolate_observer=1)
