from pyweb.contract_http_range_policy import *

def test_contract_1():
    assert resolve_range('bytes=-3',10)==(7,9)

def test_contract_2():
    assert range_length(2,5)==4

def test_contract_3():
    assert content_range('bytes=2-4',10)=='bytes 2-4/10'

def test_contract_4():
    assert b'abcdef'[range_slice('bytes=1-3',6)]==b'bcd'

def test_contract_5():
    assert unsatisfied_range(10)=='bytes */10'
