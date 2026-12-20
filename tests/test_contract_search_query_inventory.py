from pyweb.contract_search_query_inventory import *

def test_contract_1():
    assert query_terms('HELLO World')==('hello','world')

def test_contract_2():
    assert unique_terms('a b a')==('a','b')

def test_contract_3():
    assert shared_terms('a b','b c')==('b',)

def test_contract_4():
    assert missing_terms('a b','b c')==('a',)

def test_contract_5():
    assert query_coverage('a b','b c')==.5
