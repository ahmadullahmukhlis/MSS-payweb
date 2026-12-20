from pyweb.contract_billing_payment_plan import *

def test_contract_1():
    assert remaining_installments([10,20],[5,20])==(5,0)

def test_contract_2():
    assert plan_balance([10,20],[5,20])==5

def test_contract_3():
    assert completed_installments([10,20],[5,20])==1

def test_contract_4():
    assert next_unpaid_installment([10,20],[10,5])==1

def test_contract_5():
    assert plan_complete([10],[10])
