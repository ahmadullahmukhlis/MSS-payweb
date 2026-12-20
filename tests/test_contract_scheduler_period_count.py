from pyweb.contract_scheduler_period_count import *

def test_contract_1():
    assert elapsed_slots(0,65,20)==3

def test_contract_2():
    assert last_elapsed_slot(10,65,20)==50

def test_contract_3():
    assert next_elapsed_slot(10,65,20)==70

def test_contract_4():
    assert slot_remainder(0,65,20)==5

def test_contract_5():
    assert missed_slots(0,65,20,2)==1
