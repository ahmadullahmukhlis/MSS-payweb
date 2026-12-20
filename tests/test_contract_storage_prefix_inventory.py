from pyweb.contract_storage_prefix_inventory import *

def test_contract_1():
    assert prefix_objects(['a/x','b/y'],'a/')==('a/x',)

def test_contract_2():
    assert prefix_count(['a/x','a/y'],'a/')==2

def test_contract_3():
    assert not prefix_exists(['b/y'],'a/')

def test_contract_4():
    assert relative_keys(['a/x'],'a/')==('x',)

def test_contract_5():
    assert immediate_children(['a/x/y','a/x/z','a/b'],'a/')==('b','x')
