from pyweb.contract_ai_vector_distance import *
import pytest

def reject(fn):
    with pytest.raises(ValueError):
        fn()
    return True

def test_contract_1():
    assert vector_distance([0,0],[3,4])==5

def test_contract_2():
    assert vector_distance([1,2],[1,2])==0

def test_contract_3():
    assert vector_distance([-1],[2])==3

def test_contract_4():
    assert reject(lambda:vector_distance([1],[1,2]))

def test_contract_5():
    assert reject(lambda:vector_distance([float('nan')],[0]))
