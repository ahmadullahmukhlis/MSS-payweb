from pyweb.contract_storage_copy_plan import *

def test_contract_1():
    assert missing_objects({'a':'1'},{})==('a',)

def test_contract_2():
    assert stale_objects({'a':'1'},{'a':'2'})==('a',)

def test_contract_3():
    assert copy_objects({'a':'1','b':'2'},{'b':'3'})==('a','b')

def test_contract_4():
    assert extra_objects({}, {'a':'1'})==('a',)

def test_contract_5():
    assert inventory_synced({'a':'1'},{'a':'1'})
