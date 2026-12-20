from pyweb.contract_metrics_change import *

def test_contract_1():
    assert metric_delta(3,5)==2

def test_contract_2():
    assert absolute_change(5,3)==2

def test_contract_3():
    assert relative_change(10,15)==.5

def test_contract_4():
    assert change_direction(5,3)=='down'

def test_contract_5():
    assert threshold_crossed(3,5,4)
