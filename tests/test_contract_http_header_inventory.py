from pyweb.contract_http_header_inventory import *

def test_contract_1():
    assert normalize_name('Content-Type')=='content-type'

def test_contract_2():
    assert header_values([('X-A','1'),('x-a','2')],'X-A')==('1','2')

def test_contract_3():
    assert unique_header([('X-A','1')],'x-a')=='1'

def test_contract_4():
    assert without_header([('A','1'),('B','2')],'a')==(('B','2'),)

def test_contract_5():
    assert replace_header([('A','1')],'a','2')==(('a','2'),)
