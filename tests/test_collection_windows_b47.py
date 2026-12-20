import pytest
from pyweb.collection_windows import sliding_windows as w
def test_contract_1():
    assert list(w([1,2,3],2))==[(1,2),(2,3)]

def test_contract_2():
    assert list(w([],2))==[]

def test_contract_3():
    assert list(w([1],2))==[]

def test_contract_4():
    assert list(w([1],2,partial=True))==[(1,)]

def test_contract_5():
    assert list(w([1,2,3],2,partial=True))==[(1,2),(2,3),(3,)]

def test_contract_6():
    assert list(w(range(6),2,stride=3))==[(0,1),(3,4)]

def test_contract_7():
    assert list(w(range(4),2,stride=2))==[(0,1),(2,3)]

def test_contract_8():
    with pytest.raises(ValueError):list(w([],0))

def test_contract_9():
    with pytest.raises(ValueError):list(w([],2,stride=True))

def test_contract_10():
    from itertools import count
    assert next(w(count(),3))==(0,1,2)
