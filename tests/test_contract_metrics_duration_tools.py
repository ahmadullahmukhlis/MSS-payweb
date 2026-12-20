from pyweb.contract_metrics_duration_tools import *
import hashlib

def test_contract_1():
    assert seconds_to_ms(1.5)==1500

def test_contract_2():
    assert ms_to_seconds(500)==.5

def test_contract_3():
    assert mean_duration([2,4])==3

def test_contract_4():
    assert duration_range([2,7,3])==5

def test_contract_5():
    assert slow_count([1,2,3],2)==1
