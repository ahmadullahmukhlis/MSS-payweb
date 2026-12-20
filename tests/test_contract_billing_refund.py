from pyweb.contract_billing_refund import *
from datetime import date

def test_contract_1():
    assert refundable_balance(100,30)==70

def test_contract_2():
    assert can_refund(100,30,70)

def test_contract_3():
    assert refund_total(100,30,20)==50

def test_contract_4():
    assert refund_status(100,100)=='full'

def test_contract_5():
    assert refund_fraction(100,25)==.25
