from pyweb.contract_metrics_histogram import *

def test_contract_1():
    assert cumulative_buckets([1,2,3],[1,2])==(1,2)

def test_contract_2():
    assert exclusive_buckets([1,2,3],[1,2])==(1,1,1)

def test_contract_3():
    assert histogram_overflow([1,2,3],[2])==1

def test_contract_4():
    assert histogram_count([1,2,3],[2])==3

def test_contract_5():
    assert histogram_sum([1,2,3],[2])==6
