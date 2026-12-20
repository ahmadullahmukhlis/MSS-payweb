from pyweb.contract_http_date_policy import *

def test_contract_1():
    assert http_date(0)=='Thu, 01 Jan 1970 00:00:00 GMT'

def test_contract_2():
    assert parse_http_date(http_date(30))==30

def test_contract_3():
    assert canonical_http_date(http_date(60))==http_date(60)

def test_contract_4():
    assert modified_after(1,http_date(0))

def test_contract_5():
    assert date_age(http_date(10),30)==20
