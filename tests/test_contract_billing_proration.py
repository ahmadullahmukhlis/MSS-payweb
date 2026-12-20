from pyweb.contract_billing_proration import *

def test_contract_1():
    assert earned_amount(100,1,4)==25

def test_contract_2():
    assert unused_amount(100,1,4)==75

def test_contract_3():
    assert upgrade_charge(100,200,1,4)==75

def test_contract_4():
    assert period_fraction(1,4)==.25

def test_contract_5():
    assert proration_summary(100,1,4)=={'earned':25,'unused':75}
