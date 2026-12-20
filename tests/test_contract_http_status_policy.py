from pyweb.contract_http_status_policy import *
from datetime import date

def test_contract_1():
    assert status_class(204)==2

def test_contract_2():
    assert is_informational(103)

def test_contract_3():
    assert is_redirect(307)

def test_contract_4():
    assert is_client_error(422)

def test_contract_5():
    assert is_server_error(503)
