from pyweb.contract_notification_delivery_latency import *
from datetime import date

def test_contract_1():
    assert delivery_latencies([(1,3),(2,6)])==(2,4)

def test_contract_2():
    assert average_delivery_latency([(1,3),(2,6)])==3

def test_contract_3():
    assert maximum_delivery_latency([(1,3),(2,6)])==4

def test_contract_4():
    assert delayed_delivery_count([(1,3),(2,6)],3)==1

def test_contract_5():
    assert delivery_latency_range([(1,3),(2,6)])==2
