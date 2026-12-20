from pyweb.contract_http_vary_policy import *

def test_contract_1():
    assert vary_names('Accept, ACCEPT')==('accept',)

def test_contract_2():
    assert merge_vary('Accept','Origin')=='accept, origin'

def test_contract_3():
    assert varies_on('*','Origin')

def test_contract_4():
    assert not vary_cacheable('*')

def test_contract_5():
    assert remove_vary('Accept, Origin','origin')=='accept'
