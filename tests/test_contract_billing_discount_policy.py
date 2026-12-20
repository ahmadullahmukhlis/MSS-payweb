from pyweb.contract_billing_discount_policy import *

def test_contract_1():
    assert fixed_discount(10,20)==10

def test_contract_2():
    assert percentage_discount(100,1250)==13

def test_contract_3():
    assert discounted_total(100,30)==70

def test_contract_4():
    assert capped_discount(100,5000,20)==20

def test_contract_5():
    assert discount_summary(10,20)=={'discount':10,'net':0}
