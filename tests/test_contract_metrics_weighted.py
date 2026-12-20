from pyweb.contract_metrics_weighted import *

def test_contract_1():
    assert weighted_sum([2,4],[1,3])==14

def test_contract_2():
    assert weight_total([2,4],[1,3])==4

def test_contract_3():
    assert weighted_mean([2,4],[1,3])==3.5

def test_contract_4():
    assert weighted_variance([2,4],[1,1])==1

def test_contract_5():
    assert weighted_stddev([2,4],[1,1])==1
