from pyweb.contract_billing_installments import *

def test_contract_1():
    assert installment_amounts(10,3)==(4,3,3)

def test_contract_2():
    assert installment_due(10,3,1)==3

def test_contract_3():
    assert cumulative_due(10,3,2)==7

def test_contract_4():
    assert remaining_principal(10,3,2)==3

def test_contract_5():
    assert installment_schedule(5,2)==((1,3),(2,2))
