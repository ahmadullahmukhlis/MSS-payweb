from pyweb.contract_queue_capacity_policy import *

def test_contract_1():
    assert worker_capacity(3,2)==6

def test_contract_2():
    assert free_slots(3,2,5)==1

def test_contract_3():
    assert dispatch_count(3,2,4,9)==2

def test_contract_4():
    assert required_workers(7,3)==3

def test_contract_5():
    assert worker_utilization(3,2,3)==.5
