from pyweb.contract_storage_manifest import *

def test_contract_1():
    assert content_manifest({}) == ()

def test_contract_2():
    assert content_manifest({'b':b'x','a':b'y'})[0][0] == 'a'

def test_contract_3():
    assert content_manifest({'a':b'abc'})[0][1] == 3

def test_contract_4():
    assert content_manifest({'a':b'x'}) != content_manifest({'a':b'y'})

def test_contract_5():
    assert content_manifest({'a':b''})[0][2] == 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
