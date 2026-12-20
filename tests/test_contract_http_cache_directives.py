from pyweb.contract_http_cache_directives import *

def test_contract_1():
    assert parse_directives('Public, max-age=30')=={'public':None,'max-age':'30'}

def test_contract_2():
    assert max_age('max-age=60')==60

def test_contract_3():
    assert prohibits_storage('no-store')

def test_contract_4():
    assert requires_validation('no-cache')

def test_contract_5():
    assert not shared_cache_permitted('private')
