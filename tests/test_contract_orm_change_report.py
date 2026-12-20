from pyweb.contract_orm_change_report import *

def test_contract_1():
    assert added_fields({'a':1},{'a':1,'b':2})==('b',)

def test_contract_2():
    assert removed_fields({'a':1},{})==('a',)

def test_contract_3():
    assert modified_fields({'a':1},{'a':2})==('a',)

def test_contract_4():
    assert dirty_fields({'a':1,'b':2},{'a':3,'c':4})==('a','b','c')

def test_contract_5():
    assert not record_is_dirty({'a':1},{'a':1})
