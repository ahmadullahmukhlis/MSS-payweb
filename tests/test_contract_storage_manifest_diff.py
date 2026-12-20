from pyweb.contract_storage_manifest_diff import *

def test_contract_1():
    assert inventory_bytes({'a':2,'b':3})==5

def test_contract_2():
    assert inventory_growth({'a':2},{'a':4})==2

def test_contract_3():
    assert growing_objects({'a':2},{'a':3})==('a',)

def test_contract_4():
    assert shrinking_objects({'a':3},{'a':2})==('a',)

def test_contract_5():
    assert largest_objects({'a':2,'b':4},1)==(('b',4),)
