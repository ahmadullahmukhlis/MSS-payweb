from pyweb.contract_queue_timestamp_audit import *

def test_contract_1():
    assert wait_time(1,4)==3

def test_contract_2():
    assert execution_time(1,4,9)==5

def test_contract_3():
    assert turnaround_time(1,4,9)==8

def test_contract_4():
    assert lifecycle_state(1,4)=='running'

def test_contract_5():
    assert pending_age(1,10)==9
