from pyweb.contract_search_result_page import *

def test_contract_1():
    assert page_count(21,10)==3

def test_contract_2():
    assert page_has_next(21,2,10)

def test_contract_3():
    assert page_has_previous(21,3,10)

def test_contract_4():
    assert page_item_count(21,3,10)==1

def test_contract_5():
    assert page_item_span(21,3,10)==(21,21)
