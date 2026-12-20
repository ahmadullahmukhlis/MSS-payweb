from pyweb.contract_telemetry_counter_delta import *

def test_contract_1():
    assert counter_delta(3,8)==5

def test_contract_2():
    assert counter_reset(8,3)

def test_contract_3():
    assert reset_aware_delta(8,3)==3

def test_contract_4():
    assert counter_rate(2,8,3)==2

def test_contract_5():
    assert counter_total([1,2,3])==6
