from pyweb.contract_cache_tag_index import *
from datetime import date

def test_contract_1():
    assert normalized_tags(['b','a','a'])==('a','b')

def test_contract_2():
    assert shared_tags(['a','b'],['b'])==('b',)

def test_contract_3():
    assert missing_tags(['a','b'],['a'])==('b',)

def test_contract_4():
    assert matches_all_tags(['a'],['a','b'])

def test_contract_5():
    assert not matches_any_tag(['a'],['b'])
