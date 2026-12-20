from pyweb.contract_metrics_confusion_rates import *

def test_contract_1():
    assert false_positive_rate(3,1,4,2)==.2

def test_contract_2():
    assert false_negative_rate(3,1,4,2)==.4

def test_contract_3():
    assert negative_predictive_value(3,1,4,2)==2/3

def test_contract_4():
    assert error_rate(3,1,4,2)==.3

def test_contract_5():
    assert balanced_accuracy(3,1,4,2)==.7
