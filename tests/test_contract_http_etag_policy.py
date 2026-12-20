from pyweb.contract_http_etag_policy import *

def test_contract_1():
    assert parse_etag('W/"abc"')==(True,'abc')

def test_contract_2():
    assert strong_match('"abc"','"abc"') and not strong_match('W/"abc"','"abc"')

def test_contract_3():
    assert weak_match('W/"abc"','"abc"')

def test_contract_4():
    assert content_etag(b'')=='"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"'

def test_contract_5():
    assert weaken_etag('"abc"')=='W/"abc"'
