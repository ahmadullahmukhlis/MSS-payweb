from pyweb.contract_money_rounding import *

def test_contract_1():
    assert round_ratio(5,2)==2

def test_contract_2():
    assert round_ratio(7,2)==4

def test_contract_3():
    assert round_ratio(-5,2,mode='half_up')==-3

def test_contract_4():
    assert round_ratio(-7,3,mode='toward_zero')==-2

def test_contract_5():
    assert round_ratio(8,3)==3
