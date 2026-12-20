from pyweb.contract_queue_rate_window import *

def test_contract_1():
    assert window_start(65,60)==60

def test_contract_2():
    assert window_reset(65,60)==120

def test_contract_3():
    assert remaining_capacity(3,5)==2

def test_contract_4():
    assert not admission_allowed(4,5,2)

def test_contract_5():
    assert admission_delay(65,60,5,5)==55
