from pyweb.contract_orm_page_bounds import *
import pytest

def reject(fn):
    with pytest.raises(ValueError):
        fn()
    return True

def test_contract_1():
    assert page_bounds(1,20)==(0,20)

def test_contract_2():
    assert page_bounds(3,20)==(40,20)

def test_contract_3():
    assert page_bounds(2,10,max_offset=10)==(10,10)

def test_contract_4():
    assert reject(lambda:page_bounds(3,10,max_offset=10))

def test_contract_5():
    assert reject(lambda:page_bounds(0,20))
