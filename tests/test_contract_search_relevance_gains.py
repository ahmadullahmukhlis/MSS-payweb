from pyweb.contract_search_relevance_gains import *
from datetime import date

def test_contract_1():
    assert cumulative_gain([3,2,1])==6

def test_contract_2():
    assert discounted_gain([1,0])==1

def test_contract_3():
    assert ideal_discounted_gain([0,1])==1

def test_contract_4():
    assert normalized_discounted_gain([2,1])==1

def test_contract_5():
    assert positive_relevance_count([0,2,1])==2
