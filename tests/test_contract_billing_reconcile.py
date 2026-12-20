from pyweb.contract_billing_reconcile import *

def test_contract_1():
    assert settlement_total([10,20])==30

def test_contract_2():
    assert settlement_difference(30,20)==-10

def test_contract_3():
    assert settlement_status(10,12)=='excess'

def test_contract_4():
    assert fee_net(100,3)==97

def test_contract_5():
    assert reconciliation_summary(30,[10,20])=={'actual':30,'difference':0,'status':'balanced'}
