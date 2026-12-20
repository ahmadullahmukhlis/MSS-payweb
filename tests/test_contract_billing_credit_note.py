from pyweb.contract_billing_credit_note import *

def test_contract_1():
    assert credit_remaining(100,20)==80

def test_contract_2():
    assert credit_allowed(100,20,80)

def test_contract_3():
    assert apply_credit(100,20,30)==50

def test_contract_4():
    assert credit_status(100,100)=='full'

def test_contract_5():
    assert credit_summary(100,20)=={'remaining':80,'status':'partial'}
