from pyweb.contract_http_media_type import *

def test_contract_1():
    assert media_type_parts('TEXT/HTML')==('text','html')

def test_contract_2():
    assert canonical_media_type('Application/JSON')=='application/json'

def test_contract_3():
    assert media_top_level('image/png')=='image'

def test_contract_4():
    assert structured_suffix('application/problem+json')=='json'

def test_contract_5():
    assert is_json_media('application/problem+json')
