from pyweb.contract_cache_counter_policy import *

def test_contract_1():
    assert increment_counter(2,3)==5

def test_contract_2():
    assert decrement_counter(5,2)==3

def test_contract_3():
    assert clamp_counter(10,0,5)==5

def test_contract_4():
    assert not counter_within(-1,0,5)

def test_contract_5():
    assert compare_and_increment(3,3)==4 and compare_and_increment(3,2) is None
