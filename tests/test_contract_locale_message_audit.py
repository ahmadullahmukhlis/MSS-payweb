from pyweb.contract_locale_message_audit import *
from datetime import date

def test_contract_1():
    assert placeholder_names('{b} {a} {a}')==('a','b')

def test_contract_2():
    assert missing_placeholders('{a} {b}','{a}')==('b',)

def test_contract_3():
    assert extra_placeholders('{a}','{a} {b}')==('b',)

def test_contract_4():
    assert compatible_placeholders('{a} {b}','{b} {a}')

def test_contract_5():
    assert missing_message_values('{a} {b}',{'a':1})==('b',)
