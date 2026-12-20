from pyweb.contract_metrics_sample_window import *
from datetime import date

def test_contract_1():
    assert select_window([(1,2),(2,3)],1,2)==((1,2),)

def test_contract_2():
    assert window_sum([(1,2),(2,3)],1,3)==5

def test_contract_3():
    assert window_count([(1,2)],2,3)==0

def test_contract_4():
    assert window_mean([(1,2),(2,4)],1,3)==3

def test_contract_5():
    assert window_peak([(1,2),(2,4)],1,3)==4
