from pyweb.contract_storage_path_policy import *

def test_contract_1():
    assert path_parts('a/b')==('a','b')

def test_contract_2():
    assert object_basename('a/b')=='b'

def test_contract_3():
    assert object_parent('a/b')=='a'

def test_contract_4():
    assert join_object_path('a','b/c')=='a/b/c'

def test_contract_5():
    assert is_descendant('a','a/b') and not is_descendant('a','ab/c')
