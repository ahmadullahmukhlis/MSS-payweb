from pyweb.contract_metrics_availability import *

def test_contract_1():
    assert outage_windows([(1,4),(3,5)],0,10)==((1,5),)

def test_contract_2():
    assert downtime([(1,4),(3,5)],0,10)==4

def test_contract_3():
    assert uptime([(1,4),(3,5)],0,10)==6

def test_contract_4():
    assert availability([(1,4),(3,5)],0,10)==.6

def test_contract_5():
    assert outage_count([(1,4),(3,5)],0,10)==1
