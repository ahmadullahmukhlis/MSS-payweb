from pyweb.contract_queue_attempt_policy import *

def test_contract_1():
    assert attempts_remaining(2,5)==3

def test_contract_2():
    assert not can_retry(5,5)

def test_contract_3():
    assert next_attempt(2,5)==3

def test_contract_4():
    assert attempt_progress(2,4)==.5

def test_contract_5():
    assert attempt_status(5,5)=='exhausted'
