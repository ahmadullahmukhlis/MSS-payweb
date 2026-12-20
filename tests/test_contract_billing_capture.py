from pyweb.contract_billing_capture import *
from datetime import date

def test_contract_1():
    assert capturable(100,30)==70

def test_contract_2():
    assert capture_allowed(100,30,70)

def test_contract_3():
    assert capture_balance(100,30,20)==50

def test_contract_4():
    assert capture_status(100,100)=='full'

def test_contract_5():
    assert capture_fraction(100,25)==.25
