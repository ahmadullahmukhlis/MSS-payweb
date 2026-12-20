from pyweb.contract_queue_dependency_plan import *

def test_contract_1():
    assert ready_jobs({'a':[],'b':['a']})==('a',)

def test_contract_2():
    assert dependency_layers({'a':[],'b':['a']})==(('a',),('b',))

def test_contract_3():
    assert execution_order({'b':['a'],'a':[]})==('a','b')

def test_contract_4():
    assert blocked_jobs({'a':[],'b':['a']})==('b',)

def test_contract_5():
    assert dependency_depth({'a':[],'b':['a'],'c':['b']})==3
