from pyweb.contract_http_query_pairs import *

def test_contract_1():
    assert query_pairs('a=1&a=2')==(('a','1'),('a','2'))

def test_contract_2():
    assert query_values('a=1&a=2','a')==('1','2')

def test_contract_3():
    assert query_without('a=1&b=2','a')=='b=2'

def test_contract_4():
    assert query_replace('a=1','a','x y')=='a=x+y'

def test_contract_5():
    assert query_duplicates('a=1&a=2')==('a',)
