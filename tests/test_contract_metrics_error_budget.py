from pyweb.contract_metrics_error_budget import *

def test_contract_1():
    assert error_budget(1000,1)['remaining']==0

def test_contract_2():
    assert error_budget(1000,2)['breached']

def test_contract_3():
    assert error_budget(0,0)['allowed']==0

def test_contract_4():
    assert error_budget(999,0)['allowed']==0

def test_contract_5():
    assert error_budget(5,1,target_ppm=0)['remaining']==4
