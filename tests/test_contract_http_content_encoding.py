from pyweb.contract_http_content_encoding import *

def test_contract_1():
    assert encoding_tokens('GZip, br')==('gzip','br')

def test_contract_2():
    assert encoding_header(' GZIP,br')=='gzip, br'

def test_contract_3():
    assert decoding_order('gzip, br')==('br','gzip')

def test_contract_4():
    assert encoding_supported('gzip',['gzip'])

def test_contract_5():
    assert unsupported_encodings('gzip, br',['gzip'])==('br',)
