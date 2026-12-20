from pyweb.contract_queue_throughput import *

def test_contract_1():
    assert job_rate(10,2)==5

def test_contract_2():
    assert net_drain_rate(10,4,2)==3

def test_contract_3():
    assert drain_seconds(10,10,4,2)==4

def test_contract_4():
    assert projected_backlog(10,3,5)==8

def test_contract_5():
    assert backlog_growing(5,3)
