import pytest
from itertools import repeat
from types import SimpleNamespace
from pyweb.security_authorization_regression_matrix import assert_access_matrix as check
class Client:
    def __init__(self):self.calls=[]
    def request(self,*a,**kw):self.calls.append((a,kw));return SimpleNamespace(status_code=403)
def case(**kw):return {'method':'GET','path':'/private','status':403,**kw}

def test_contract_1():
    assert check(Client(),[case()])==[403]

def test_contract_2():
    assert check(Client(),[])==[]

def test_contract_3():
    c=Client();check(c,[case(method='POST',json={'a':1})]);assert c.calls[0][1]['json']=={'a':1}

def test_contract_4():
    c=Client();check(c,[case()]);assert c.calls[0][1]['follow_redirects'] is False

def test_contract_5():
    with pytest.raises(AssertionError):check(Client(),[case(status=200)])

def test_contract_6():
    c=Client()
    with pytest.raises(ValueError):check(c,[case(),case(path='//external')])
    assert c.calls==[]

def test_contract_7():
    with pytest.raises(ValueError):check(Client(),[case(path='/x'+chr(92)+'y')])

def test_contract_8():
    with pytest.raises(ValueError):check(Client(),[case(status=True)])

def test_contract_9():
    with pytest.raises(ValueError):check(Client(),[case(method='get')])

def test_contract_10():
    with pytest.raises(ValueError):check(Client(),repeat(case()))
