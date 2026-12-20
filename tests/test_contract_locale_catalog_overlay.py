from pyweb.contract_locale_catalog_overlay import *
from datetime import date

def test_contract_1():
    assert overlay_catalogs([{'a':'x'},{'a':'y','b':'z'}])=={'a':'x','b':'z'}

def test_contract_2():
    assert translation_source([{}, {'a':'x'}],'a')==1

def test_contract_3():
    assert fallback_only_keys([{'a':'x'},{'b':'y'}])==('b',)

def test_contract_4():
    assert shadowed_keys([{'a':'x'},{'a':'y'}])==('a',)

def test_contract_5():
    assert effective_key_count([{'a':'x'},{'a':'y','b':'z'}])==2
