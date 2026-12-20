from pyweb.contract_http_cors_inventory import *

def test_contract_1():
    assert normalize_origin('https://EXAMPLE.com:443')=='https://example.com'

def test_contract_2():
    assert allowed_origins(['https://a','https://a'])==('https://a',)

def test_contract_3():
    assert origin_allowed('https://a',['https://a'])

def test_contract_4():
    assert missing_origins(['https://a'],[])==('https://a',)

def test_contract_5():
    assert common_origins(['https://a'],['https://a','https://b'])==('https://a',)
