from pyweb.contract_release_inventory_tools import *

def test_contract_1():
    assert added_artifacts({}, {'a':'a'*64})==('a',)

def test_contract_2():
    assert removed_artifacts({'a':'a'*64},{})==('a',)

def test_contract_3():
    assert modified_artifacts({'a':'a'*64},{'a':'b'*64})==('a',)

def test_contract_4():
    assert unchanged_artifacts({'a':'a'*64},{'a':'a'*64})==('a',)

def test_contract_5():
    assert same_inventory({'a':'a'*64},{'a':'a'*64})
