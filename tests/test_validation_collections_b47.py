import pytest
from pyweb.validation_collections import min_items,max_items,exact_items,duplicate_indices
def test_contract_1():
    assert min_items([1],1)

def test_contract_2():
    assert max_items([],0)

def test_contract_3():
    assert exact_items([1],1)

def test_contract_4():
    with pytest.raises(ValueError):min_items([],True)

def test_contract_5():
    with pytest.raises(ValueError):max_items([],-1)

def test_contract_6():
    with pytest.raises(ValueError):exact_items([],1.5)

def test_contract_7():
    assert duplicate_indices([1,2,1,1])==[2,3]

def test_contract_8():
    assert duplicate_indices(['A','a'],key=str.lower)==[1]

def test_contract_9():
    with pytest.raises(ValueError):duplicate_indices([[]])

def test_contract_10():
    assert duplicate_indices([])==[]
