from pyweb.contract_storage_content_address import *

def test_contract_1():
    assert content_address(b'').startswith('sha256:e3b0')

def test_contract_2():
    assert len(address_digest(content_address(b'a')))==64

def test_contract_3():
    assert address_matches(content_address(b'a'),b'a')

def test_contract_4():
    assert address_path(content_address(b'')).startswith('e3/b0/')

def test_contract_5():
    assert len(address_inventory([b'a',b'a',b'b']))==2
