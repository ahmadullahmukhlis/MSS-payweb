from pyweb.contract_http_content_length import *
from datetime import date

def test_contract_1():
    assert parse_length('123')==123

def test_contract_2():
    assert canonical_length('001')=='1'

def test_contract_3():
    assert resolve_lengths(['2','02'])==2

def test_contract_4():
    assert length_matches('3',b'abc')

def test_contract_5():
    assert enforce_length_budget('5',5)==5
