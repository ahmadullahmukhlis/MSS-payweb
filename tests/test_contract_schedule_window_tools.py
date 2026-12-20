from pyweb.contract_schedule_window_tools import *
import hashlib

def test_contract_1():
    assert not contains_time(1,3,3)

def test_contract_2():
    assert window_duration(1,3)==2

def test_contract_3():
    assert intersect_windows((1,3),(2,4))==(2,3)

def test_contract_4():
    assert shift_window(1,3,-2)==(-1,1)

def test_contract_5():
    assert split_window(1,3,2)==((1,2),(2,3))
