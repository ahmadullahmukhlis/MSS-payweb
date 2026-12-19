from pyweb.contract_scheduler_slot_alignment import *

def test_contract_1():
    assert aligned_slot(67,60)==60

def test_contract_2():
    assert aligned_slot(60,60,next_slot=True)==120

def test_contract_3():
    assert aligned_slot(-1,60)==-60

def test_contract_4():
    assert aligned_slot(67,60,origin=10)==10

def test_contract_5():
    assert aligned_slot(70,60,origin=10)==70
