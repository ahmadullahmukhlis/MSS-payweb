from pyweb.contract_metrics_distribution import *

def test_contract_1():
    assert population_mean([1,3])==2

def test_contract_2():
    assert population_variance([1,3])==1

def test_contract_3():
    assert population_stddev([1,3])==1

def test_contract_4():
    assert standardized_values([1,3])==(-1,1)

def test_contract_5():
    assert coefficient_of_variation([1,3])==.5
