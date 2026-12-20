from pyweb.contract_telemetry_percentile import *

def test_contract_1():
    assert nearest_rank([3,1,2],0) == 1

def test_contract_2():
    assert nearest_rank([3,1,2],100) == 3

def test_contract_3():
    assert nearest_rank([3,1,2],50) == 2

def test_contract_4():
    assert nearest_rank([7],95) == 7

def test_contract_5():
    assert nearest_rank([1,1,5,9],75) == 5
