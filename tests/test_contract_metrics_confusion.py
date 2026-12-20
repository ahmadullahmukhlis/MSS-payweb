from pyweb.contract_metrics_confusion import *

def test_contract_1():
    assert accuracy(3,1,4,2)==.7

def test_contract_2():
    assert precision(3,1,4,2)==.75

def test_contract_3():
    assert recall(3,1,4,2)==.6

def test_contract_4():
    assert specificity(3,1,4,2)==.8

def test_contract_5():
    assert f1_score(3,1,4,2)==2/3
