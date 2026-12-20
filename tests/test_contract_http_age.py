from pyweb.contract_http_age import *
import pytest

def reject(fn):
    with pytest.raises(ValueError):
        fn()
    return True

def test_contract_1():
    assert remaining_freshness(60,10,5)==45

def test_contract_2():
    assert remaining_freshness(60,60,0)==0

def test_contract_3():
    assert remaining_freshness(60,100,1)==0

def test_contract_4():
    assert remaining_freshness(0,0,0)==0

def test_contract_5():
    assert reject(lambda:remaining_freshness(60,-1,0))
