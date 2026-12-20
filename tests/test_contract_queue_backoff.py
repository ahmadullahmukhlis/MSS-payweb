from pyweb.contract_queue_backoff import *

def test_contract_1():
    assert retry_delay(1) == 1

def test_contract_2():
    assert retry_delay(3) == 4

def test_contract_3():
    assert retry_delay(10000) == 300

def test_contract_4():
    assert retry_delay(4,base=3,multiplier=3,cap=50) == 50

def test_contract_5():
    assert retry_delay(999,multiplier=1) == 1
