from pyweb.contract_billing_exchange_ratio import *

def test_contract_1():
    assert convert_floor(5,1,2)==2

def test_contract_2():
    assert convert_ceil(5,1,2)==3

def test_contract_3():
    assert convert_half_even(5,1,2)==2 and convert_half_even(7,1,2)==4

def test_contract_4():
    assert conversion_exact(6,1,2)

def test_contract_5():
    assert conversion_remainder(5,1,2)==1
