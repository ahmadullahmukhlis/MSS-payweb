from pyweb.contract_http_method_policy import *
from datetime import date

def test_contract_1():
    assert method_name('PATCH')=='PATCH'

def test_contract_2():
    assert is_safe('GET') and not is_safe('POST')

def test_contract_3():
    assert is_idempotent('PUT')

def test_contract_4():
    assert not method_allows_response_body('HEAD',200)

def test_contract_5():
    assert allow_header(['POST','GET','GET'])=='GET, POST'
