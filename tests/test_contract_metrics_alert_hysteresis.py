from pyweb.contract_metrics_alert_hysteresis import *

def test_contract_1():
    assert alert_active(8,3,7)

def test_contract_2():
    assert alert_transition(3,3,7,True)=='closed'

def test_contract_3():
    assert alert_states([8,5,3],3,7)==(True,True,False)

def test_contract_4():
    assert alert_count([8,5,3],3,7)==2

def test_contract_5():
    assert alert_openings([8,3,8],3,7)==2
