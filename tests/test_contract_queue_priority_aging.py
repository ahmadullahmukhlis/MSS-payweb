from pyweb.contract_queue_priority_aging import *

def test_contract_1():
    assert effective_priority(5,0)==5

def test_contract_2():
    assert effective_priority(5,59)==5

def test_contract_3():
    assert effective_priority(5,60)==6

def test_contract_4():
    assert effective_priority(5,600,interval=30)==25

def test_contract_5():
    assert effective_priority(99,999)==100
