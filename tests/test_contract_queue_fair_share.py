from pyweb.contract_queue_fair_share import *

def test_contract_1():
    assert fair_allocations([10,10,1],8)==(4,3,1)

def test_contract_2():
    assert unmet_demand([3,3],4)==(1,1)

def test_contract_3():
    assert spare_capacity([1,2],5)==2

def test_contract_4():
    assert fully_served([1,2],3)

def test_contract_5():
    assert allocation_ratio([4,4],4)==.5
