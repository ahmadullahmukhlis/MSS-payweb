from pyweb.contract_orm_field_projection import *
from datetime import date

def test_contract_1():
    assert select_fields({'a':1,'b':2},['a'])=={'a':1}

def test_contract_2():
    assert exclude_fields({'a':1,'b':2},['a'])=={'b':2}

def test_contract_3():
    assert absent_fields({'a':1},['a','b'])==('b',)

def test_contract_4():
    assert projection_complete({'a':1},['a'])

def test_contract_5():
    assert strict_projection({'a':1,'b':2},['b'])=={'b':2}
