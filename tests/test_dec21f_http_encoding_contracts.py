from pyweb.http_content_encoding_policy import encoding_header,is_identity,decode_order,require_single_encoding,parse_encoding_headers,require_identity,encoding_report,gzip_encode,gzip_decode,decode_body

def test_encoding_header():
    assert encoding_header(['gzip','br'])=='gzip, br'

def test_is_identity():
    assert is_identity('identity')

def test_decode_order():
    assert decode_order('gzip, br')==('br','gzip')

def test_require_single_encoding():
    assert require_single_encoding('')=='identity'

def test_parse_encoding_headers():
    assert parse_encoding_headers(['gzip','br'])==('gzip','br')

def test_require_identity():
    assert require_identity('')=='identity'

def test_encoding_report():
    assert encoding_report('gzip')['compressed']

def test_gzip_encode():
    assert gzip_encode(b'a')[:2]==b'\x1f\x8b'

def test_gzip_decode():
    assert gzip_decode(gzip_encode(b'hello'))==b'hello'

def test_decode_body():
    assert decode_body(b'a','identity')==b'a'
