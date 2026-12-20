from pyweb.contract_queue_deduplication import *

def test_contract_1():
    assert unique_jobs(['a','a','b'])==('a','b')

def test_contract_2():
    assert duplicate_jobs(['a','b','a'])==('a',)

def test_contract_3():
    assert duplicate_count(['a','a'])==1

def test_contract_4():
    assert new_jobs(['a','b'],['a'])==('b',)

def test_contract_5():
    assert duplicate_ratio(['a','a'])==.5
