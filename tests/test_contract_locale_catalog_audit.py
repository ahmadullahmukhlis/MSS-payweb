from pyweb.contract_locale_catalog_audit import *

def test_contract_1():
    assert missing_keys({'a':'x'},{})==('a',)

def test_contract_2():
    assert extra_keys({}, {'a':'x'})==('a',)

def test_contract_3():
    assert blank_keys({'a':' ','b':'x'})==('a',)

def test_contract_4():
    assert translated_ratio({'a':'x','b':'y'},{'a':'z'})==.5

def test_contract_5():
    assert changed_keys({'a':'x'},{'a':'y'})==('a',)
