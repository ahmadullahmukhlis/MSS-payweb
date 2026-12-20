from pyweb.contract_metrics_moving_average import *

def test_contract_1():
    assert rolling_sum([1,2,3],2)==(3,5)

def test_contract_2():
    assert rolling_mean([1,2,3],2)==(1.5,2.5)

def test_contract_3():
    assert rolling_min([3,1,2],2)==(1,1)

def test_contract_4():
    assert rolling_max([3,1,2],2)==(3,2)

def test_contract_5():
    assert rolling_range([3,1,2],2)==(2,1)
