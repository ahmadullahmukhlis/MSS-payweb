from pyweb.contract_money_breakdown import *
import hashlib

def test_contract_1():
    assert net_amount(100,20)==80

def test_contract_2():
    assert outstanding_amount(100,120)==0

def test_contract_3():
    assert overpayment(100,120)==20

def test_contract_4():
    assert signed_adjustment(100,-30)==70

def test_contract_5():
    assert tax_inclusive_total(100,15)==115
