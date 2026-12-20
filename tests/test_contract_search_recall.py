from pyweb.contract_search_recall import *

def test_contract_1():
    assert retrieval_at_k(['a'],['a'],1)['precision'] == 1

def test_contract_2():
    assert retrieval_at_k(['a'],['a','b'],1)['recall'] == .5

def test_contract_3():
    assert retrieval_at_k(['a'],[],1)['recall'] == 0

def test_contract_4():
    assert retrieval_at_k(['b','a'],['a'],1)['hits'] == 0

def test_contract_5():
    assert retrieval_at_k(['a'],['a'],2)['precision'] == .5
