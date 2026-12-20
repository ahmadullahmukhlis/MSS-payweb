from pyweb.contract_billing_allocation import *

def test_contract_1():
    assert allocate_minor_units(10,[1,1,1]) == (4,3,3)

def test_contract_2():
    assert allocate_minor_units(10,[1,3]) == (3,7)

def test_contract_3():
    assert allocate_minor_units(0,[1,2]) == (0,0)

def test_contract_4():
    assert allocate_minor_units(9,[0,1]) == (0,9)

def test_contract_5():
    assert sum(allocate_minor_units(999,[2,3,4])) == 999
