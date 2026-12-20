from pyweb.contract_event_delivery_report import *

def test_contract_1():
    assert delivered_count([True,False,True])==2

def test_contract_2():
    assert failed_count([True,False])==1

def test_contract_3():
    assert failed_positions([False,True,False])==(0,2)

def test_contract_4():
    assert delivery_ratio([True,False])==.5

def test_contract_5():
    assert delivery_complete([True,True])
