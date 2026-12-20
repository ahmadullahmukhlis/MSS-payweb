from pyweb.contract_metrics_sample_quality import *

def test_contract_1():
    assert valid_samples([1,None,2])==(1,2)

def test_contract_2():
    assert missing_sample_count([None,1])==1

def test_contract_3():
    assert sample_completeness([1,None])==.5

def test_contract_4():
    assert missing_sample_positions([None,1,None])==(0,2)

def test_contract_5():
    assert sample_mean([1,None,3])==2
