from pyweb.contract_queue_routing_table import *

def test_contract_1():
    assert route_job('email',{'email':'mail'})=='mail'

def test_contract_2():
    assert queue_names({'a':'x','b':'x'})==('x',)

def test_contract_3():
    assert jobs_for_queue('x',{'b':'x','a':'x'})==('a','b')

def test_contract_4():
    assert unrouted_jobs(['a','b','b'],{'a':'x'})==('b',)

def test_contract_5():
    assert routing_counts({'a':'x','b':'x'})=={'x':2}
