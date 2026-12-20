from pyweb.contract_http_retry_after import *

def test_contract_1():
    assert retry_seconds('30',100)==30

def test_contract_2():
    assert capped_retry('30',100,10)==10

def test_contract_3():
    assert retry_timestamp('30',100)==130

def test_contract_4():
    assert retry_due('30',100,130)

def test_contract_5():
    assert format_retry_seconds(30)=='30'
