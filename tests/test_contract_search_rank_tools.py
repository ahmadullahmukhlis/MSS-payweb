from pyweb.contract_search_rank_tools import *

def test_contract_1():
    assert reciprocal_rank(['a','b'],['b'])==.5

def test_contract_2():
    assert first_relevant_rank(['a'],['b']) is None

def test_contract_3():
    assert missed_relevant(['a'],['a','b'])==('b',)

def test_contract_4():
    assert irrelevant_results(['a','b'],['b'])==('a',)

def test_contract_5():
    assert rank_displacement(['a','b'],['b','a'])=={'a':1,'b':-1}
